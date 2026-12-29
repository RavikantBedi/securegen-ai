import os

from .ai import serve_metrics
from .worker import run

if __name__ == "__main__":
    if os.getenv("AI_ENABLED", "false").lower() != "true":
        raise SystemExit("AI disabled")
    serve_metrics()
    run("ai", max(1, min(4, int(os.getenv("LMSTUDIO_MAX_CONCURRENCY", "1")))))
