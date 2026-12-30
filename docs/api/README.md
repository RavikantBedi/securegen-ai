# HTTP interface

The browser calls the edge under the same origin. Send JSON for all POST requests, including an empty object for an action with no parameters. Responses use UTC timestamps and UUID job identifiers. HTTP errors from the API use a short `detail` message. The edge may return a different error format. Use the `X-Request-ID` response header when reporting problems.

| Method | Route | Request and result |
|---|---|---|
| POST | /api/register | Email and password as `email` and `password`. Password length 10 to 128. Returns 201 and creates a ten-credit account. Use fictional .test addresses in assessment. |
| POST | /api/login | Same body. Issues the HttpOnly, SameSite Strict `sg` session cookie for eight hours. Secure is set when the trusted proxy reports HTTPS. Only local assessment, development and test environments are supported. |
| POST | /api/logout | Revokes the current server session and clears the cookie. |
| GET | /api/me | Profile, role, funded, available, reserved, consumed, job counts, AI enablement, renderer and reconciler heartbeat flags. |
| POST | /api/generate | See below. Returns 202 with `job_id`, `status_url`, `status` and `credits_reserved`. |
| GET | /api/jobs | Own records, newest first. Optional `status` filter and one-based `page`. Returns `items` and `total`, ten per page. |
| POST | /api/history-check | After a history 429, submit the integer sum of the two challenge values in `answer`. A correct reply grants one additional page for 30 seconds. Three replies per minute. |
| GET | /api/jobs/{id} | Own job, original request ID, settings, attempts, stages, timestamps, draft if present, artifact availability and safe result or error. |
| POST | /api/jobs/{id}/approve | Submit `{"script": …}` with the complete validated draft from detail, including edited storyboard. Once per review. Returns job ID and queued status. |
| GET | /api/jobs/{id}/video | Inline MP4 for the owner if available. A single byte range returns 206 or 416. Simulation produces a receipt only. |
| POST | /api/jobs/{id}/cancel | Send `{}`. The owner can cancel queued, processing, retrying or review work. Returns 200 with status `failed` and stage `cancelled` on cancellation or replay. Another terminal state returns 409. |
| POST | /api/jobs/{id}/retry | Only for a failed job. Creates a new reservation and job. Reuse one key across retransmissions. |
| GET | /api/credits/history | Paginated grant, reserve, consume and release events with amount, ID, job reference and timestamp. |
| GET | /api/admin | Server-authorized operator counts, health, recent errors, security events and mismatch count. |
| GET | /health/live, /health/ready, /metrics | Process liveness, database and queue readiness, internal Prometheus scrape. |

## Submitting work

Send an `Idempotency-Key` UUID header on generation and manual retry. Persist the key across a network retry. The API normalizes the body before computing a fingerprint. Changing input while reusing a key returns 409.

```json
{
  "title": "Fictional notebook",
  "description": "A notebook with a deep blue cover",
  "mode": "simulation"
}
```

The API defaults to `simulation` for compatibility. The studio explicitly sends `template` with a base64 JPEG or PNG in `image` and a settings object such as `{"duration":15,"aspect":"16:9","cta":"Explore the range"}`. Use single-line printable ASCII with up to 40 characters in the title, 120 in the description and 28 in the CTA. The template accepts English, the same aspect and duration choices as AI, up to 4 MiB per image, 32–4096 pixels per side and at most 12 million pixels. A full queue of 20 unfinished template jobs returns 429 before a new reservation. Images and videos are purged seven days after completion.

Local AI requires mode `ai`, a JPEG or PNG in `image` as raw base64, and accepts `settings` containing audience, language, duration (15 or 30), tone, objective, cta, platform and aspect (16:9, 9:16 or 1:1). Title length 1–100 and description 1–800 after trimming. AI availability in the profile reflects configuration, not a live inference check. Review the draft within one hour of initial submission. AI input images and videos expire seven days after terminal settlement. Job metadata and script revisions persist.

Handle 401 by signing in, 403 by checking role or origin, 404 by checking the current account and artifact availability, 409 by checking funds or state, 410 by uploading a fresh image, 422 by correcting inputs, 429 by backing off and 503 by checking service health. Poll only the returned URL. Stop at review, succeeded or failed. Logout and browser closure do not cancel work.

## Administration

Register the synthetic operator locally. From the Compose directory run `docker compose run --rm migrate python -m backend.admin operator@example.test` using that exact registered address. Existing sessions for the promoted account are revoked. Sign in again. Only a trusted operator with deployment access should run this command. Local registration does not establish email ownership. Verify that you created the target account before promotion.

For assessment only, `docker compose exec -T api python -m backend.fault JOB_UUID` marks a pending simulation to fail after both processing attempts. The control has no HTTP route. Verify one reserve and one release. The worker log carries the initial request ID and job ID.
