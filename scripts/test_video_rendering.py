import json
import tempfile
import time
from pathlib import Path

from backend.ai import SIZES, inspect_video, normalize_image, render
from scripts.test_storyboard import sample
from scripts.test_vision_inference import fixture


def test_render():
    image = normalize_image(fixture())
    for aspect, size in SIZES.items():
        t = time.monotonic()
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "test.mp4"
            path.write_bytes(render(sample(), image, aspect))
            print(
                json.dumps(
                    dict(
                        **inspect_video(path, size, 15),
                        elapsed=round(time.monotonic() - t, 3),
                    )
                ),
                flush=True,
            )


if __name__ == "__main__":
    test_render()
