# ORIGINAL REQUIREMENTS

## A1 · 2
POST /api/generate returns 202 and ID promptly · Separate worker consumes Redis · Sleep 30–90 seconds · GET /api/jobs/{id} tracks state · Bound retries and fail safely · Reserve consistently · Debit once on success · Release abandoned and failed holds

## A2 · 2
Define application · Worker · Queue · Database · Network isolation · Secret references · Reproduce setup · Deploy · Roll back · Environment example without secrets

## A3 · 2
Request rate · Error rate · Response time · Queue depth · Job failure rate · Worker health · Live dashboard · Three actionable alerts · Frontend incident detected within 300s · Traceable JSON logs · Dashboard screenshot · Firing screenshot

## A4 · 2
50 concurrent authenticated submissions · Throughput · Response distribution · Failures · Queue behaviour · Identify limit · Change and repeat · Exact environment and script

## B5 · 3
Summarize fictional incident · Impact · Cause · Detection gap · Exact IST timeline p1 · Five prioritized owned actions · Identify affected users · Idempotent refunds · Prevention and detection

## B6 · 3
Authorized inventory · Inspect client assets · Inspect browser traffic · Classify public and private · Authentication · Cross-account isolation · Admin access · DB grants · Private storage · WAF · Rate limiting · Bot challenge · Controlled page reads · Bulk API mitigation · Control limits · Findings register · Visual risk evidence · First fix retest · Second fix retest

## B7 · 3
Dependency scan · Secret scan · Image scan · CI gates vs warnings · Two security alerts · Response runbook

## C · 4
Public GitHub with code and scripts · System diagram p2 · Trust boundary diagram p3 · Monitoring proof · Security proof · Load report · Security methodology · 2–4 page postmortem · Setup deployment rollback · Incident instructions · Known limits

## S · 5
Free only · No payment · Only own app · No third-party tests · No secrets · Fictional data labelled · No destructive work or DoS · No credential attacks or extraction · No bypass · Own work and AI disclosure · 72h from receipt p1 or request extension · Email form same address viewable links

## AI · brief
Private LM Studio model list · Text request · Vision request · Validated analysis · Ad script · Storyboard · Revisions · MP4 verification · Download authorization · Offline release · Bounded dedicated worker · Metrics · Five synthetic examples

## UX · brief
Register login logout · Dashboard · Studio · History pagination and filters · Credit activity · Admin · Responsive keyboard navigation

PDF read pp1–5. Friday IST 10:05 manual frontend release, 10:20 all Generate clicks fail with charges while registration works, 12:40 WhatsApp complaint, 13:30 localhost:8000/api identified, 14:10 manual rollback, 312 failures unrefunded. See postmortem. Evaluation weights 20/20/15/15/10/10/10. Suggested checkpoints 8,24,48,64,72 hours.
