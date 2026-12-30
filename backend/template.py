"""Offline product spot. Only normalized pixels and user-approved copy enter the video."""

import colorsys
import math
import subprocess
import tempfile
import threading
from html import escape
from pathlib import Path

import pyvips as vips

from .ai import SIZES, inspect_video, render_errors, render_time

FPS = 24
TIMEOUT = 90


def _palette(photo):
    # Ignore neutral backdrops when choosing the accent. Keep lightness fixed so
    # even a black or white upload gets high-contrast typography.
    sample = photo.resize(32 / max(photo.width, photo.height))
    pixels = iter(bytes(sample.write_to_memory()))
    rgb = max(zip(pixels, pixels, pixels), key=lambda p: max(p) - min(p))
    hue = colorsys.rgb_to_hls(*[n / 255 for n in rgb])[0]
    if max(rgb) - min(rgb) < 32:
        hue = 0.46

    def shade(lightness, saturation):
        return [round(c * 255) for c in colorsys.hls_to_rgb(hue, lightness, saturation)]

    return shade(0.11, 0.48), shade(0.78, 0.94), shade(0.96, 0.45)


def _text(value, width, height, start):
    # Pango wraps words and falls back to characters for long product names.
    for size in range(start, 13, -2):
        mask = vips.Image.text(
            escape(" ".join(value.split())),
            font=f"DejaVu Sans Bold {size}",
            width=width,
            wrap="word-char",
        )
        if mask.width <= width and mask.height <= height:
            return mask
    raise ValueError("Copy does not fit this format")


def _panel(size, palette, index, title, description, cta):
    w, h = size
    ink, accent, paper = palette
    bg, fg, detail = [(ink, paper, accent), (accent, ink, ink), (paper, ink, ink)][
        index
    ]
    pad = 48 if h > 400 else 32
    width = w - 2 * pad
    headline = _text(
        description if index == 1 else title,
        width,
        h - 2 * pad - (98 if index == 2 else 0),
        54 if index == 1 else 106,
    )
    # All SVG input is fixed geometry. User copy is rendered separately.
    art = vips.Image.svgload_buffer(
        b'<svg xmlns="http://www.w3.org/2000/svg" width="88" height="28">'
        b'<path d="M10 26L24 2M30 26L44 2M50 26L64 2" stroke="white" stroke-width="12"/>'
        b"</svg>"
    )[3]
    panel = vips.Image.black(w, h, bands=3).new_from_image(bg)
    y = (h - headline.height) // 2
    if index == 2:
        label = _text(cta, width - 106, 48, 32)
        button = vips.Image.svgload_buffer(
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="80">'
            f'<rect width="{width}" height="80" rx="40" fill="white"/>'
            f'<path transform="translate({width - 61} 40)" d="M0 0H30M16 -14L30 0L16 14" '
            'stroke="black" stroke-width="4" fill="none"/></svg>'.encode()
        )[0]
        y = (h - headline.height - 98) // 2
        by = y + headline.height + 26
        panel = button.embed(pad, by, w, h).ifthenelse(ink, panel, blend=True)
        panel = label.embed(pad + 30, by + (80 - label.height) // 2, w, h).ifthenelse(
            paper, panel, blend=True
        )
    elif y >= 76:
        panel = art.embed(pad - 4, y - 64, w, h).ifthenelse(detail, panel, blend=True)
    return (
        headline.embed(pad, y, w, h)
        .ifthenelse(fg, panel, blend=True)
        .cast("uchar")
        .copy_memory()
    )


def _frames(size, count, photo, title, description, cta):
    w, h = size
    wide = w > h
    pw, ph = (680, h) if wide else (w, 400 if w == h else 720)
    panel_size = (w - pw, h) if wide else (w, h - ph)
    palette = _palette(photo)
    hero = photo.thumbnail_image(pw, height=ph)
    x, y = (pw - hero.width) // 2, (ph - hero.height) // 2
    # Pad out to the panel before applying motion. Even a narrow panorama
    # never needs an oversized intermediate image to fill the background.
    product = (
        hero.embed(x, y, pw, ph, extend="copy")
        .gaussblur(24)
        .insert(hero, x, y)
        .copy_memory()
    )
    previous = None
    for scene in range(3):
        panel = _panel(panel_size, palette, scene, title, description, cta)
        for tick in range(count):
            # Close in on details during the middle shot. Start and finish with
            # the entire product visible, including non-square source photos.
            t = tick / (count - 1)
            zoom = (1 + 0.10 * t, 1.42 - 0.24 * t, 1.08 - 0.08 * t)[scene]
            # Keep the optical centre fixed at sub-pixel precision.
            shot = product.affine(
                [zoom, 0, 0, zoom],
                oarea=[0, 0, pw, ph],
                odx=(pw - 1) * (1 - zoom) / 2,
                ody=(ph - 1) * (1 - zoom) / 2,
                extend="copy",
            )
            if wide:
                frame = (
                    shot.join(panel, "horizontal")
                    if scene == 1
                    else panel.join(shot, "horizontal")
                )
            else:
                frame = shot.join(panel, "vertical")
            # A short eased push joins adjacent scenes without a blank poster.
            if previous is not None and tick < 12:
                offset = round(w * (1 - math.cos(math.pi * (tick + 1) / 12)) / 2)
                frame = previous.join(frame, "horizontal").crop(offset, 0, w, h)
            yield frame.write_to_memory()
        previous = frame.copy_memory()


def _encode(frames, size, path):
    # Stream to the encoder with backpressure. A timer also interrupts a blocked
    # pipe write if the encoder hangs. No unbounded frame or stderr collection.
    w, h = size
    args = [
        "ffmpeg",
        "-nostdin",
        "-v",
        "error",
        "-f",
        "rawvideo",
        "-pixel_format",
        "rgb24",
        "-video_size",
        f"{w}x{h}",
        "-framerate",
        str(FPS),
        "-i",
        "pipe:0",
        "-filter_threads",
        "1",
        "-c:v",
        "libx264",
        "-threads",
        "2",
        "-preset",
        "veryfast",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        "-maxrate",
        "3M",
        "-bufsize",
        "3M",
        str(path),
    ]
    with subprocess.Popen(
        args, stdin=subprocess.PIPE, stderr=subprocess.DEVNULL
    ) as proc:
        watchdog = threading.Timer(TIMEOUT, proc.kill)
        watchdog.start()
        try:
            with proc.stdin:
                for frame in frames:
                    proc.stdin.write(frame)
            if proc.wait() != 0:
                raise RuntimeError("Encoder interrupted")
        finally:
            watchdog.cancel()
            if proc.poll() is None:
                proc.kill()


@render_time.time()
@render_errors.count_exceptions()
def render(title: str, description: str, settings: dict, image: bytes) -> bytes:
    size = SIZES[settings["aspect"]]
    seconds = settings["duration"]
    if seconds not in (15, 30):
        raise ValueError("Unsupported duration")
    photo = vips.Image.jpegload_buffer(image, fail_on="warning").copy_memory()
    frames = _frames(
        size, FPS * seconds // 3, photo, title, description, settings["cta"]
    )
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "spot.mp4"
        _encode(frames, size, path)
        inspect_video(path, size, seconds, expected_frames=FPS * seconds)
        return path.read_bytes()
