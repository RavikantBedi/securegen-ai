# SecureGen AI · evaluation package

[Current browser and monitoring evidence](../docs/evidence/v3/README.md) · [Sample MP4](../docs/evidence/v3/zest.mp4) · [Renderer recovery](../docs/runbooks/renderer.md)

**Local demonstration only.** This assessment uses fictional accounts and products. Open the [project README](../README.md), [interview walkthrough](../docs/interview.md) and [requirements matrix](../.project-memory/REQUIREMENTS_MATRIX.md). Candidate review and submission are pending.

| Deliverable | Local evidence | Remaining work |
|---|---|---|
| 1. Repository | [Source and setup](../README.md), [workflow](../.github/workflows/verify.yml), [AI disclosure](../.project-memory/AI_USAGE.md) | [Public repository](https://github.com/RavikantBedi/securegen-ai) · [CI runs](https://github.com/RavikantBedi/securegen-ai/actions). Production deployment remains blocked. |
| 2. Visuals | [System](../docs/architecture/system.svg), [trust boundaries](../docs/architecture/security.svg), [data](../docs/architecture/data.svg), [states](../docs/architecture/states.svg) | Reflect local topology only. |
| 3. Operations | [Dashboard](../docs/evidence/v3/operations.png), [firing](../docs/evidence/v3/offline.png), [resolution](../docs/evidence/v3/alerts.jsonl), [drill](../docs/evidence/drill.json) | Only a local webhook. |
| 4. Security | [Visual assessment](../docs/architecture/assessment.svg), [findings and retests](../docs/security/README.md) | [Scanner fixes and retest](../docs/security/recheck.md). Check main before release. |
| 5. Reports | [Load](../docs/performance/README.md), [controls](../docs/evidence/final-controls.json), [independent review](../docs/review.md), [evidence](../docs/evidence/README.md) | Single host, no remote verification. |
| 6. Fictional incident | [Two-page PDF](../docs/incident-response/postmortem.pdf), [editable source](../docs/incident-response/postmortem.py) | Refund design is a proposal for the case. |
| 7. Runbooks | [Deployment and rollback](../docs/deployment/README.md), [incident response](../docs/runbooks/incident.md), [monitoring](../docs/monitoring/README.md), [limitations](../.project-memory/KNOWN_ISSUES.md) | Full disaster cutover and external routing pending. |

## Submission safeguards

Confirm the receipt timestamp, 72-hour deadline and original submission form from the candidate email. Use the application email and viewable links only after reviewing all artifacts and authorizing publication. If more time is needed, request an extension before the deadline. Source publication was authorized separately. No form submission, email or payment was performed.

The [acceptance checklist](acceptance.md) maps individual exercises and the expanded AI criteria to records.
