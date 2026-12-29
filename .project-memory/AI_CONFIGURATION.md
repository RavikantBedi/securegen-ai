# AI CONFIGURATION

LM Studio is the sole provider. Qwen3 VL 8B (`qwen/qwen3-vl-8b`) was advertised on Windows loopback and privately reachable from Docker Desktop via host.docker.internal port 1234. Use the AI profile and AI_ENABLED=true together. Concurrency 1, HTTP operation timeout 120 s, two extra attempts, 1024 output tokens, temperature 0.4. Credentials belong in the operator environment only. See [runbook](../docs/ai.md).
