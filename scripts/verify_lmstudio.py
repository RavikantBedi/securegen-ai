"""Independent probe. Use only fictional fixtures."""

import base64
import json
import os
import time
from datetime import UTC, datetime

import httpx


def probe(image=None, models_only=False):
    base = os.getenv("LMSTUDIO_BASE_URL", "http://127.0.0.1:1234/v1").rstrip("/")
    if base not in ("http://127.0.0.1:1234/v1", "http://host.docker.internal:1234/v1"):
        raise ValueError("Private assessment endpoint required")
    model = os.getenv("LMSTUDIO_MODEL", "qwen/qwen3-vl-8b")
    key = os.getenv("LMSTUDIO_API_KEY")
    headers = {"Content-Type": "application/json"}
    if key:
        headers["Authorization"] = "Bearer " + key

    def call(path, body=None):
        t = time.monotonic()
        with httpx.Client(
            trust_env=False, follow_redirects=False, timeout=120, headers=headers
        ) as client:
            res = (
                client.post(base + path, json=body) if body else client.get(base + path)
            )
            result = res.raise_for_status().json()
        print(
            json.dumps(
                {
                    "at": datetime.now(UTC).isoformat(),
                    "endpoint": path,
                    "model": model,
                    "seconds": round(time.monotonic() - t, 3),
                    "vision": bool(image),
                }
            ),
            flush=True,
        )
        return result

    assert model in [m["id"] for m in call("/models")["data"]]
    if models_only:
        return
    content = [
        {
            "type": "text",
            "text": "Name the color and object in this image in a short phrase."
            if image
            else "Say the English word for 7.",
        }
    ]
    if image:
        content.append(
            {
                "type": "image_url",
                "image_url": {
                    "url": "data:image/png;base64," + base64.b64encode(image).decode()
                },
            }
        )
    result = call(
        "/chat/completions",
        {
            "model": model,
            "messages": [{"role": "user", "content": content}],
            "max_tokens": 128,
            "temperature": 0,
        },
    )
    reply = result["choices"][0]["message"]["content"].lower()
    if not reply:
        raise ValueError("Missing text output")
    print(
        json.dumps(
            {
                "parsed": bool(reply),
                "expected": ("blue" in reply and ("cup" in reply or "mug" in reply))
                if image
                else "seven" in reply,
            }
        ),
        flush=True,
    )


if __name__ == "__main__":
    probe()
