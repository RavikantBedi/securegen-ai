"""Exercise the edge maps in an isolated network namespace."""

import os
import subprocess
from pathlib import Path

config = Path("infra/edge.conf").read_text()
assert "proxy_set_header X-Forwarded-For $remote_addr;" in config
assert "proxy_set_header X-Forwarded-Proto $origin_scheme;" in config
assert "set_real_ip_from 172.30.87.2;" in config
for trusted in (False, True):
    source = config.replace("172.30.87.2", "127.0.0.1") if trusted else config
    source = source.replace(
        "listen 8080;",
        'listen 8080; location = /inspect { return 200 "$remote_addr $origin_scheme"; }',
    )
    output = subprocess.check_output(
        [
            "docker",
            "run",
            "--rm",
            "--network",
            "none",
            "-i",
            "securegen-edge:" + os.getenv("VERSION", "dev"),
            "sh",
            "-ec",
            """cat >/tmp/site
sed 's@/etc/nginx/conf.d/default.conf@/tmp/site@' /etc/nginx/nginx.conf >/tmp/test.conf
nginx -c /tmp/test.conf
wget -qO- --header='X-Forwarded-For: 192.0.2.5' --header='X-Forwarded-Proto: https' http://127.0.0.1:8080/inspect""",
        ],
        input=source.encode(),
    )
    assert output == (b"192.0.2.5 https" if trusted else b"127.0.0.1 http"), output
    print("trusted" if trusted else "untrusted", output.decode())
