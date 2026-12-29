"""Versioned local deployment. Use --rollback with an existing compatible tag."""

import os
import re
import subprocess
import sys
import time
from urllib.request import urlopen

from preflight import validate


def compose(*args):
    subprocess.run(["docker", "compose", *args], check=True)


def main():
    version = sys.argv[1]
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._-]{0,60}", version):
        raise SystemExit("Expected a version tag")
    os.environ["VERSION"] = version
    os.environ["BASE_URL"] = "http://127.0.0.1:" + os.environ.get("PORT", "8080")
    os.environ.setdefault("EVIDENCE", "tmp/deployment-" + version)
    validate()
    targets = []
    if "--rollback" not in sys.argv:
        compose("build")
    else:
        # A rollback must not execute a previous image's migration against newer data.
        schema = subprocess.check_output(
            [
                "docker",
                "compose",
                "exec",
                "-T",
                "db",
                "psql",
                "-U",
                "postgres",
                "-d",
                "securegen",
                "-Atc",
                "select max(version) from schema_versions",
            ],
            text=True,
        ).strip()
        if schema != "2":
            raise SystemExit("Only a running v2 database supports this rollback.")
        targets = ["--no-deps", "api", "edge", "worker", "reconcile", "probe", "inbox"]
        images = ["app", "edge", "probe"]
        if "ai" in os.environ.get("COMPOSE_PROFILES", "").split(","):
            targets.append("aiworker")
            images.append("media")
        for service in images:
            subprocess.run(
                [
                    "docker",
                    "image",
                    "inspect",
                    "--format",
                    "{{.Id}}",
                    f"securegen-{service}:{version}",
                ],
                check=True,
            )
        compose(
            "run",
            "--rm",
            "--no-deps",
            "api",
            "python",
            "-c",
            "from backend.db import require_schema",
        )
    compose(
        "up",
        "-d",
        "--no-build",
        "--pull",
        "missing",
        "--wait",
        "--wait-timeout",
        "180",
        *targets,
    )
    for attempt in range(20):
        try:
            with urlopen(
                os.environ["BASE_URL"] + "/health/ready", timeout=3
            ) as response:
                assert response.status == 200
            break
        except OSError:
            if attempt == 19:
                raise
            time.sleep(2)
    subprocess.run([sys.executable, "tests/browser.py"], check=True)


if __name__ == "__main__":
    main()
