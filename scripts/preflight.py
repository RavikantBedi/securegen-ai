"""Reject unsupported public profiles and environment-specific browser assets."""

import os
import re
import subprocess
from pathlib import Path


def validate():
    if os.environ.get("APP_ENV", "assessment") not in {
        "assessment",
        "test",
        "development",
    }:
        raise SystemExit("TLS and public deployment require separate configuration")
    for file in Path("frontend").iterdir():
        if file.suffix not in {".js", ".html", ".css", ".svg"}:
            raise SystemExit(f"Unexpected public asset {file.name}")
        source = file.read_text(encoding="utf8")
        if re.search(
            r"localhost|127\.0\.0\.1|host\.docker\.internal|LMSTUDIO|DATABASE_URL|REDIS_URL|PRIVATE KEY|https?://(?!www\.w3\.org/)",
            source,
            re.IGNORECASE,
        ):
            raise SystemExit(f"Private configuration or external host in {file}")
    subprocess.run(["docker", "compose", "--profile", "ai", "config", "-q"], check=True)
    print("Local profile and public asset checks passed")


if __name__ == "__main__":
    validate()
