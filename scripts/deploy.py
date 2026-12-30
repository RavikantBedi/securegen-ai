"""Versioned local deployment. Use --rollback with an existing compatible tag."""

import argparse
import json
import os
import re
import subprocess
import sys
import time
from urllib.parse import urlencode
from urllib.request import urlopen

from preflight import validate


def compose(*args):
    subprocess.run(["docker", "compose", *args], check=True)


def check_monitoring():
    """Ensure the active monitoring service sees workers, credits and rule updates."""
    prom = "http://127.0.0.1:" + os.environ.get("PROM_PORT", "9090")
    query = (
        'sg_worker_up{mode="template"} == 1 '
        'and on(job,instance) sg_worker_up{mode="simulation"} == 1 '
        "and on(job,instance) sg_reconciler_up == 1 "
        "and on(job,instance) sg_mismatches == 0 "
        "and on(job,instance) sg_template_oldest_seconds >= 0 "
        "and on(job,instance) studio:failures >= 0"
    )
    url = prom + "/api/v1/query?" + urlencode({"query": query})
    for _ in range(20):
        try:
            with urlopen(url, timeout=3) as response:
                payload = json.load(response)
            if payload["data"]["result"]:
                return
        except OSError:
            pass  # The server may still be restoring its metrics volume.
        time.sleep(3)
    raise SystemExit("Monitor check failed. Inspect Prometheus, workers and ledger.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("version")
    parser.add_argument("--rollback", action="store_true")
    args = parser.parse_args()
    version = args.version
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._-]{0,60}", version):
        raise SystemExit("Expected a version tag")
    os.environ["VERSION"] = version
    os.environ["BASE_URL"] = "http://127.0.0.1:" + os.environ.get("PORT", "8080")
    os.environ.setdefault("EVIDENCE", "tmp/deployment-" + version)
    validate()
    targets = []
    if not args.rollback:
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
        if schema != "3":
            raise SystemExit("Only a running v3 database supports this rollback.")
        targets = [
            "--no-deps",
            "api",
            "edge",
            "worker",
            "renderer",
            "reconcile",
            "probe",
            "inbox",
        ]
        services = subprocess.check_output(
            ["docker", "compose", "config", "--services"], text=True
        ).splitlines()
        if "aiworker" in services:
            targets.append("aiworker")
        for service in ("app", "edge", "probe", "media"):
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
            "from backend.db import require_schema; from backend.main import Generation; "
            "Generation(title='check',description='check',mode='template')",
        )
        compose(
            "run",
            "--rm",
            "--no-deps",
            "renderer",
            "python",
            "-c",
            "import backend.renderer, backend.template",
        )
    compose(
        "up",
        "-d",
        "--no-build",
        "--pull",
        "never" if args.rollback else "missing",
        "--wait",
        "--wait-timeout",
        "180",
        *targets,
    )
    promtool = ("exec", "-T", "prometheus", "promtool")
    compose(*promtool, "check", "config", "/etc/prometheus/prometheus.yml")
    compose(*promtool, "test", "rules", "/etc/prometheus/tests.yml")
    # Compose may reuse a running container across changes to mounted files.
    compose("kill", "--signal", "SIGHUP", "prometheus")
    for attempt in range(20):
        try:
            with urlopen(
                os.environ["BASE_URL"] + "/health/ready", timeout=3
            ) as response:
                if response.status != 200:
                    raise OSError("Unexpected health response")
            break
        except OSError:
            if attempt == 19:
                raise
            time.sleep(2)
    subprocess.run([sys.executable, "tests/browser.py"], check=True)
    # Playwright's bundled Chromium may lack H.264 decoding.
    media_env = os.environ.copy()
    if not media_env.get("CHROMIUM_PATH"):
        media_env.setdefault("PLAYWRIGHT_CHANNEL", "chrome")
    subprocess.run(
        [sys.executable, "tests/template_browser.py"], env=media_env, check=True
    )
    check_monitoring()


if __name__ == "__main__":
    main()
