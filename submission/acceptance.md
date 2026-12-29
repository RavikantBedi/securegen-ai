# Engineering sign-off index

Scope is the local assessment. Each row maps the expanded acceptance list to records. V means VERIFIED_LOCAL for the stated exercise, P means PARTIALLY_COMPLETE and B means BLOCKED_EXTERNAL. A local record does not imply public verification.

| Check | Status | Evidence and scope |
|---|---|---|
| 1. Documented startup | V | [Clean export](../docs/evidence/rollback-release.txt) with separate volumes |
| 2–4. Register, login, session persistence and logout | V | [Browser](../docs/evidence/browser/journey.json), [session tests](../docs/evidence/backend-retest.txt) |
| 5–7. Persistent dashboard, submit and immediate job ID | V | [Final browser](../docs/evidence/final-browser.txt) |
| 8–11. Redis, worker, 30–90 s, status | V | [Eleven queued and drained](../docs/evidence/regression.txt) |
| 12. Browser closure | V | [Close and reopen test](../tests/browser.py), [run](../docs/evidence/browser/journey.json) |
| 13–14. Single consumption and failure release | V | [Failed trace](../docs/evidence/trace.jsonl), [balances](../docs/evidence/ledger-final.txt) |
| 15–17. Duplicate requests, concurrent credits, abandoned work | V | [Transactions and timed-out claims](../docs/evidence/backend-retest.txt) |
| 18–20. Server authorization, ownership, privileged administration | V | [Account isolation](../docs/evidence/final-browser.txt), [real video denial](../docs/evidence/ai-notebook-retake.jsonl) |
| 21–22. Migration and reproducibility | V | [Live v1 to v2](../docs/evidence/migration.txt), [fresh install](../docs/evidence/rollback-release.txt) |
| 23–24. Six metrics and active dashboard | V | [Grafana](../docs/evidence/operations.png) |
| 25–26. Operational and security alert configuration | V | [Rules](../infra/prometheus/rules.yml), [local webhook](../docs/evidence/alerts.jsonl) |
| 27–29. Incident detection within five minutes, firing and tracing | V | [40.12 s drill](../docs/evidence/drill.json), [firing](../docs/evidence/firing.png), [trace](../docs/evidence/trace.jsonl) |
| 30–31. 50 users and before/after results | V | [Three measured runs](../docs/evidence/performance.png) |
| 32–33. Security evidence and retests | V | [Findings register](../docs/security/README.md) |
| 34–36. Dependency, secret and image scanning configured | V | [Workflow](../.github/workflows/verify.yml), [dependencies](../docs/evidence/dependencies.txt), [secrets](../docs/evidence/secrets.txt), [image](../docs/evidence/trivy-probe.csv). Findings still block promotion. |
| 37. Documented CI gates | V | [Policy](../docs/security/README.md). Remote execution pending |
| 38–39. Deployment and rollback verification | V | [Compatible simulation rollout only](../docs/evidence/rollback-release.txt) |
| 40–42. System, security, visual assessment | V | [System](../docs/architecture/system.svg), [trust](../docs/architecture/security.svg), [findings](../docs/architecture/assessment.svg) |
| 43–44. Postmortem and response runbook | V | [Case](../docs/incident-response/postmortem.pdf), [runbook](../docs/runbooks/incident.md) |
| 45. AI disclosure | P | [AI usage](../.project-memory/AI_USAGE.md). Candidate review pending |
| 46–50. README, links, secret handling, genuine records and continuity | V | [README](../README.md), [link checker](../scripts/check_package.py), [Gitleaks](../docs/evidence/secrets.txt), [handoff](../.project-memory/NEXT_SESSION.md). Automated checks have finite coverage. |
| 51–52. Independent review and limitations | V | [Separate AI review](../docs/review.md), [limitations](../.project-memory/KNOWN_ISSUES.md) |
| Enhanced acceptance 1–8. Model list, text, vision, structured analysis, script and storyboard | V | [Private probes](../docs/evidence/ai-docker.jsonl), [draft](../docs/evidence/ai-review.png), [validation](../docs/evidence/ai-cooldown.txt) |
| Enhanced 9–12. Encoding, download, playback and asynchronous operation | V | [Chrome](../docs/evidence/ai-notebook-retake.jsonl), [SQL timings](../docs/evidence/ai-timing.csv) on original worker |
| Enhanced 13–18. Failure release, bounded work, telemetry, offline behavior, private endpoint and simulation independence | V | [Outage](../docs/evidence/ai-offline.jsonl), [resource samples](../docs/evidence/ai-samples.csv), [private configuration](../compose.yaml), [simulation](../docs/evidence/rollback-release.txt). Host firewall was not audited. |
| Enhanced 19–20. Evidence and limits | P | [Model report](../docs/ai.md). The source revision with reduced FFmpeg has fixture verification. Authenticated rerun on that image remains pending. |
| Receipt deadline and form submission | B | Candidate approval, original email and human verification needed. No external submission attempted. |
