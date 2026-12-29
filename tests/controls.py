"""Small, bounded access policy checks. Only the local synthetic deployment."""

import json
import os
import secrets
import time
import uuid
from collections import Counter
from datetime import UTC, datetime

import httpx

base = os.getenv("BASE_URL", "http://127.0.0.1:8080")
assert base in ("http://127.0.0.1:8080", "http://127.0.0.1:18081")
client = httpx.Client(base_url=base, trust_env=False, timeout=5)
user = {
    "email": uuid.uuid4().hex + "@example.test",
    "password": secrets.token_urlsafe(),
}
for path in ("register", "login"):
    client.post("/api/" + path, json=user).raise_for_status()
r = client.get("/")
assert "frame-ancestors 'none'" in r.headers["content-security-policy"]
assert (
    "httponly" in str(client.cookies.jar._cookies["127.0.0.1"]["/"]["sg"]._rest).lower()
)
unauthorized = [client.get("/api/admin").status_code for _ in range(5)]
assert unauthorized == [403] * 5
same = client.get("/api/me").json()
assert same["available"] == 10
result = {"utc": datetime.now(UTC).isoformat(), "admin_denials": unauthorized}
for path, n in [("/api/jobs", 35), ("/", 30)]:
    codes = Counter()
    for i in range(n):
        r = client.get(path)
        codes[r.status_code] += 1
        if codes[429] >= 4:
            break
        time.sleep(0.018)
    result[path] = dict(codes)
    if path == "/api/jobs":
        question = r.json()["challenge"]
        assert (
            client.post(
                "/api/history-check", json={"answer": sum(question)}
            ).status_code
            == 200
        )
        assert client.get(path).status_code == 200
        assert client.get(path).status_code == 429
        result["single_use"] = True
    if path == "/":
        result["challenge"] = "browser check" in r.text
print(json.dumps(result, indent=2))
assert all(429 in result[path] for path in ("/api/jobs", "/"))
assert result["challenge"]
