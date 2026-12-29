# Security retest on main

[Original failed assessment](https://github.com/RavikantBedi/securegen-ai/actions/runs/52567410500) · [Current main checks](https://github.com/RavikantBedi/securegen-ai/actions/workflows/verify.yml?query=branch%3Amain)

| Failed gate | Change | Verification |
| --- | --- | --- |
| pip-audit · GHSA-rr9w-vmjp-9cg9 | Removed Pillow from application and test dependencies. Uploads use explicit JPEG or PNG decoders with size bounds and metadata stripping. | Local audits passed for all three locks. Seven AI safety tests passed. |
| Trivy · CVE-2026-6653 | Pinned the probe to Debian Bookworm and installed only the Chromium headless shell and its runtime dependencies. This avoids the previous graphics stack's dependency on libxml2. | Check the probe scan and browser journey before promoting the image. |

The isolated regression run passed 11 database tests and drained 11 jobs with zero mismatches. The extended Chromium journey passed, including failed-job credit release. The media container produced 15-second H.264 files at 720×720, 1280×720 and 720×1280. CI repeats this render test before scanning the images.

The workflow still fails on critical package findings and on known Python dependency advisories. No exceptions were added. The older CSVs remain historical evidence. Review high-severity packages separately and track upstream fixes for source-built FFmpeg and native libraries bundled with libvips. Package scans do not cover every compiled component.

The local demonstration worker retained its private model configuration during testing. Its successful live inference and the isolated media tests cover different builds. Revalidate the authenticated end-to-end path on the replacement worker before release.
