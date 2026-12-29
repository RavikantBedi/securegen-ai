# Security retest on main

[Original failed assessment](https://github.com/RavikantBedi/securegen-ai/actions/runs/52567410500) · [Current main checks](https://github.com/RavikantBedi/securegen-ai/actions/workflows/verify.yml?query=branch%3Amain)

| Failed gate | Change | Verification |
| --- | --- | --- |
| pip-audit · GHSA-rr9w-vmjp-9cg9 | Removed Pillow from application and test dependencies. Uploads use explicit JPEG or PNG decoders with size bounds and metadata stripping. | Local audits passed for all three locks. Seven AI safety tests passed. |
| Trivy · CVE-2026-6653 | Kept the probe on Trixie and built standalone GBM from signed trixie-backports Mesa sources without Gallium or WebGPU and installed only the Chromium headless shell and its runtime dependencies. This avoids the previous graphics stack's dependency on libxml2. | Check the probe scan and browser journey before promoting the image. |

The isolated regression run passed 11 database tests and drained 11 jobs with zero mismatches. The extended Chromium journey passed, including failed-job credit release. The media container produced 15-second H.264 files at 720×720, 1280×720 and 720×1280. CI repeats this render test before scanning the images.

The workflow still fails on critical package findings and on known Python dependency advisories. No exceptions were added. The older CSVs remain historical evidence. Review high-severity packages separately and track upstream fixes for source-built GBM and FFmpeg and native libraries bundled with libvips. Package scans do not cover every compiled component.

The local demonstration worker retained its private model configuration during testing. Its successful live inference and the isolated media tests cover different builds. Revalidate the authenticated end-to-end path on the replacement worker before release.

## Phase 0 regression run

Local PostgreSQL tests reported 11 passes and one warning. Eleven jobs settled with zero mismatches. The retry lease blocks publication and claim for five seconds. Ownership misses return a generic 404 and increment the denied counter, including unknown IDs. Four page throttles returned 429 in the controlled run. The edge records status and request ID only.

The ingress reserves 172.30.87.2 for a trusted proxy that overwrites both forwarding headers. Never assign that address to an untrusted container. The isolated Nginx test substitutes loopback for the trusted peer and checks the untrusted case separately. Actual public TLS is not verified.
