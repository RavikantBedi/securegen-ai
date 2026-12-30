"""Render fictional products through the actual local encoder and decode every frame."""

import json
import subprocess
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

import pyvips as vips

from backend import template
from backend.ai import SIZES, inspect_video, normalize_image
from scripts.test_vision_inference import fixture


class TemplateVideo(unittest.TestCase):
    def test_playback(self):
        for aspect, product, duration in (
            ("16:9", "Headphones", 15),
            ("9:16", "Water bottle", 15),
            ("1:1", "Coffee mug", 30),
        ):
            with self.subTest(aspect=aspect), tempfile.TemporaryDirectory() as folder:
                image = normalize_image(fixture(product))
                settings = {
                    "aspect": aspect,
                    "duration": duration,
                    "cta": "Explore the range",
                }
                path = Path(folder) / "spot.mp4"
                start = time.monotonic()
                path.write_bytes(
                    template.render(product, "At home & on the move.", settings, image)
                )
                elapsed = time.monotonic() - start
                info = inspect_video(path, SIZES[aspect], duration)
                probe = subprocess.run(
                    [
                        "ffprobe",
                        "-v",
                        "error",
                        "-count_frames",
                        "-show_entries",
                        "stream=nb_read_frames",
                        "-of",
                        "json",
                        str(path),
                    ],
                    capture_output=True,
                    check=True,
                    timeout=30,
                )
                self.assertEqual(probe.stderr, b"")
                (stream,) = json.loads(probe.stdout)["streams"]
                frames = int(stream["nb_read_frames"])
                self.assertEqual(frames, duration * template.FPS)
                if aspect == "1:1":
                    with self.assertRaisesRegex(ValueError, "Incomplete video"):
                        inspect_video(
                            path, SIZES[aspect], duration, expected_frames=frames + 1
                        )
                print(
                    json.dumps(
                        dict(**info, frames=frames, render_seconds=round(elapsed, 2))
                    ),
                    flush=True,
                )

    def test_motion_and_copy(self):
        photo = vips.Image.jpegload_buffer(normalize_image(fixture()))
        frames = template._frames(
            SIZES["1:1"], 13, photo, "W" * 40, "W" * 120, "W" * 28
        )
        initial = bytes(next(frames))
        for _ in range(12):
            moving = next(frames)
        self.assertNotEqual(initial, bytes(moving))
        self.assertEqual(sum(1 for _ in frames), 26)

    def test_timeout_cleans_up(self):
        with (
            tempfile.TemporaryDirectory() as folder,
            patch.object(tempfile, "tempdir", folder),
            patch.object(template, "TIMEOUT", 0.001),
        ):
            settings = {"aspect": "16:9", "duration": 15, "cta": "Learn more"}
            with self.assertRaises((BrokenPipeError, RuntimeError)):
                template.render(
                    "Notebook",
                    "A blank page.",
                    settings,
                    normalize_image(fixture("Notebook")),
                )
            self.assertEqual(list(Path(folder).iterdir()), [])


if __name__ == "__main__":
    unittest.main()
