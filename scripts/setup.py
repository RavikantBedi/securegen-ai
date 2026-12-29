"""Create local random credentials once. Never print them."""

import secrets
from pathlib import Path

path = Path(".env")
if not path.exists():
    with path.open("x") as out:
        for key in (
            "POSTGRES_PASSWORD",
            "APP_PASSWORD",
            "REDIS_PASSWORD",
            "GRAFANA_PASSWORD",
        ):
            print(f"{key}={secrets.token_hex(24)}", file=out)
    path.chmod(0o600)
