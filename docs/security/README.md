# Security assessment · fictional accounts only

![Boundaries](../architecture/security.svg)

## What an agent sees

Public assets are the HTML shell, scripts, styles, artwork and page-limit guidance at the loopback Nginx edge. A browser sees the hash routes, available controls, response fields, its own job identifiers, credit display, inputs and generated material. It can automate legitimate operations and copy visible content. The admin view code is visible to everyone. The server checks the role. An administrator sees health and aggregate data. Only an operator with the migration credential can promote a registered account.

[HTTP inventory](../api/README.md) lists the routes. [Browser traffic](../evidence/browser/network.json) records URL and status only. Inspect the frontend files and run `python scripts/preflight.py` for forbidden hosts and configuration markers. There is no separate bundled source map. This check cannot identify every possible secret. Cookies stay HttpOnly and model instructions, settlement rules, connection strings and storage access stay in server processes. A public repository would disclose all tracked code, including illustrative templates. Keep genuinely proprietary prompts and logic in a separate private deployment. Minification adds no access control.

[Data design](../architecture/data.md) shows the trusted boundary. Browser clients never receive a database credential. Application queries enforce ownership for jobs and media. SQL grants protect direct ledger insertion, email edits and role escalation. A shared SQL role can read all rows. No RLS is configured. The isolated network and local environment secrets assume trusted Docker administrators. The attack surface includes localhost 8080, Grafana 3000, Prometheus 9090, Alertmanager 9093, internal PostgreSQL, Redis and exporters, the Docker daemon, filesystem backups, CI and the existing private host inference endpoint. Never expose these host ports to untrusted clients. Other local processes can read the unauthenticated monitoring endpoints.

## Verification method

- Tests use only this Compose stack and fictional data. [Backend](../evidence/backend-retest.txt) and [browser](../evidence/browser/journey.json) check separate accounts, logout, origin, ownership, restricted operator access, duplicate keys, last-credit contention, schema and settlement. [Privilege deltas](../evidence/migration.txt) confirm the upgraded database.
- Nginx restricts methods, selected malformed paths, empty user agents, body size and burst rate. The CSP restricts scripts, media and connections to the same origin. This is a small application firewall policy. It cannot classify every abusive request.
- [Controlled reads](../../tests/controls.py) stop after four throttles per target or 35 history and 30 page requests. [Results](../evidence/controls.json) show five denied privileged reads, 30 successful history reads then four 429s, and 20 successful root requests then four 429s. The user-scoped arithmetic challenge granted one more history read, then throttled again. Its answer expires after a minute and is consumed once. Scripts can solve arithmetic. The public retry page is only guidance. The generation cap, grant limit and ownership checks remain independent. IP limits can penalize shared networks, while distributed or slow activity can evade a volume threshold.
- [Notifications](../evidence/alerts.jsonl) verify both authorization and rate-limit alerts. [Screenshot](../evidence/security-alerts.png). No real users, third-party hosts or production systems were tested.

## Findings register

![Evidence map](../architecture/assessment.svg)

| Finding · priority · owner | Asset, evidence and consequence | Change, retest and remaining exposure |
|---|---|---|
| DB1 · high · database | [Before](../evidence/privileges-before.txt) runtime had direct ledger insert access, widening the scope of an application compromise. | Removed direct inserts. Trigger-owned grants, reservations and settlement. [After](../evidence/privileges-after.txt) false. A compromised job writer remains privileged. |
| DB2 · medium · identity | The same snapshot allowed email updates for locking, exposing account identifiers to unintended mutation. | Narrow owner lock function and no email update. [Live retest](../evidence/migration.txt) false. Maintenance still has privileged access. |
| AI1 · medium · integration | [Probe](../evidence/ai-probe-before.jsonl) followed a redirect outside the expected diagnostic route. No credential disclosure observed. | Diagnostic client refuses redirects. [Local fixture](../evidence/ai-probe-after.jsonl) shows one request. Live adapter already refused redirects. |
| AI2 · medium · media | [Schema](../evidence/ai-headline-before.jsonl) allowed oversized headlines, risking failure after approval. | [Constrained type](../evidence/ai-headline-after.jsonl) and [regression](../evidence/ai-cooldown.txt) reject 51 characters. Review actual typography before publication. |
| EDGE1 · high · platform | [Original image](../evidence/trivy-edge.csv) carried five critical and 34 high package findings. | Rebuilt unprivileged edge using Alpine and Nginx 1.30.9. [Rescan](../evidence/nginx-scan.txt) shows zero critical, 13 high. [Browser](../evidence/edge-test.jsonl) passed. After upgrading the remaining Alpine packages, [final scan](../evidence/nginx-final.txt) found zero high or critical and [extended browser](../evidence/final-browser.txt) passed. [Method, path and size tests](../evidence/history-check.txt) returned 405, 403 and 413. |
| SUP1 · release blocker · platform | [Pillow](../evidence/dependencies.txt), [API](../evidence/trivy-app.csv), [media](../evidence/trivy-media.csv) and [probe](../evidence/trivy-probe.csv) need dependency triage. Scanner results identify packages, not demonstrated application exploits. | JPEG and PNG allowlist, no ImageMath, fixed local media commands. Rebuild and rescan when patched packages arrive. No exception approved. The [reduced media image](../evidence/trivy-media-final.csv) contains 53 high and zero critical package findings. The build compiles a restricted FFmpeg with networking disabled. Trivy package results cannot establish absence of issues in compiled source. The original worker retains the earlier image until authenticated replacement. |
| OPS1 · high · operations | Sole reaper could stop while readiness remained green. | Added heartbeat. [Stopped and restarted](../evidence/rollback-alert.jsonl) on a disposable stack. A heartbeat alone cannot guarantee individual progress. |

See the [independent review](../review.md) for version mismatch, shared role, stale telemetry and remaining work.

## Release policy

The [workflow](../../.github/workflows/verify.yml) grants read-only contents access. Local preflight, Ruff, selected mypy checks, frontend syntax, unit checks, isolated database tests, browser and control failures block promotion. Gitleaks covers repository history in CI. A scanner failure, detected secret, critical image vulnerability or unresolved dependency finding blocks release. High image findings require review. No waiver is active. The tag job uses an assessment environment and runs a temporary deployment on the runner. Configure required reviewers in GitHub before relying on manual approval. There is no remote execution record or public deployment. There is no Node dependency tree to audit. Python locks must be regenerated from the .in files and reviewed when updating.
