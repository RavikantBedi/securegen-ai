"""Model-free video consumer. One encode per replica, on the private network."""

import shutil

from .worker import run

if __name__ == "__main__":
    if not all(shutil.which(tool) for tool in ("ffmpeg", "ffprobe")):
        raise SystemExit("Media tools unavailable")
    run("template", concurrency=1)
