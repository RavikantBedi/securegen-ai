# ARCHITECTURE DECISIONS

Use a static same-origin SPA to remove the frontend API environment substitution implicated in the fictional incident. FastAPI owns decisions. PostgreSQL jobs form a durable outbox. Redis sorted sets deduplicate waiting IDs. Conditional claims and attempt fencing permit recovery. Trigger-only settlement and partial unique indexes protect billing. A bounded AI worker connects to Windows LM Studio privately. Browser automation and monitoring use separate synthetic accounts. Compose stays local because TLS and an authorized public destination are unavailable.
