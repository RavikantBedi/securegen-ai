# SecureGen AI · evaluation package

**Decision — local demonstration ready, public release blocked.** This assessment uses fictional accounts and products. Open the [project README](../README.md), [interview walkthrough](../docs/interview.md) and [requirements matrix](../.project-memory/REQUIREMENTS_MATRIX.md). Candidate review and submission are pending.

| Deliverable | Local evidence | Remaining work |
|---|---|---|
| 1. Repository | [Source and setup](../README.md), [workflow](../.github/workflows/verify.yml), [AI disclosure](../.project-memory/AI_USAGE.md) | [Public repository](https://github.com/RavikantBedi/securegen-ai) · [CI runs](https://github.com/RavikantBedi/securegen-ai/actions). Production deployment remains blocked. |
| 2. Visuals | [System](../docs/architecture/system.svg), [trust boundaries](../docs/architecture/security.svg), [data](../docs/architecture/data.svg), [states](../docs/architecture/states.svg) | Reflect local topology only. |
| 3. Operations | [Dashboard](../docs/evidence/operations.png), [firing](../docs/evidence/firing.png), [resolution](../docs/evidence/resolved.png), [drill](../docs/evidence/drill.json) | Only a local webhook. |
| 4. Security | [Visual assessment](../docs/architecture/assessment.svg), [findings and retests](../docs/security/README.md) | [Scanner fixes and retest](../docs/security/recheck.md). Check main before release. |
| 5. Reports | [Load](../docs/performance/README.md), [controls](../docs/evidence/final-controls.json), [independent review](../docs/review.md), [evidence](../docs/evidence/README.md) | Single host, no remote verification. |
| 6. Fictional incident | [Two-page PDF](../docs/incident-response/postmortem.pdf), [editable source](../docs/incident-response/postmortem.py) | Refund design is a proposal for the case. |
| 7. Runbooks | [Deployment and rollback](../docs/deployment/README.md), [incident response](../docs/runbooks/incident.md), [monitoring](../docs/monitoring/README.md), [limitations](../.project-memory/KNOWN_ISSUES.md) | Full disaster cutover and external routing pending. |

## Conservative internal estimate

This estimate credits observed local results. The evaluator determines actual marks.

| Category | Estimate | Verified evidence and most useful improvement |
|---|---:|---|
| DevOps and infrastructure | 17/20 | Queue, concurrency, compatible rollback and restore verified. Exercise abrupt process loss under load. |
| Application and API | 15/20 | Sessions, role checks, owner denial and validation. Harden TLS deployment and session operations. |
| Database | 11/15 | Trigger guards, grants, uniqueness and contention. Separate runtime roles and add scoped row policies. |
| Bot and scraping | 10/15 | Bounded history and page tests, one-use challenge. Measure shared-client false positives and add stronger verification. |
| Monitoring and incident | 9/10 | Two outage drills, local notifications and trace. Add independently hosted paging. |
| CI/CD | 5/10 | Local scanning and checks, release definition. Review the latest hosted assessment and remaining high findings. |
| Communication | 9/10 | Diagrams, screenshots, reports, limitations. Reproduce with the candidate and document their verification. |
| Total | **76/100** | No selection prediction. |

## Submission safeguards

Confirm the receipt timestamp, 72-hour deadline and original submission form from the candidate email. Use the application email and viewable links only after reviewing all artifacts and authorizing publication. If more time is needed, request an extension before the deadline. Source publication was authorized separately. No form submission, email or payment was performed.

The [acceptance checklist](acceptance.md) maps individual exercises and the expanded AI criteria to records.
