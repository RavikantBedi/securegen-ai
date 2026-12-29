# Local deployment and recovery

Run commands from the repository root. These instructions target a private assessment using synthetic data. Windows PowerShell 7 and Docker Desktop with Linux containers were used for verification. Linux operators can use the same Python and Compose commands with an activated virtual environment. Keep the project name, checkout directory and secrets stable across updates. Never run two Compose projects under the same name.

## Initial deployment

Use Python 3.12, Docker Compose v2, and a working connection to the package and image registries. In a fresh checkout, activate a virtual environment. On Windows use `.venv\Scripts\Activate.ps1` and on POSIX use `. .venv/bin/activate` after creating it with `python -m venv .venv`.

```sh
python -m pip install -r tests/tools.lock
python -m playwright install chromium
python scripts/setup.py
python scripts/deploy.py v2a
```

On a minimal Linux host install Chromium OS dependencies as needed. The setup script creates an ignored local environment file once. Keep its values private, preserve a secure backup, restrict access to its owner and use separate values per installation. Avoid logging expanded Compose configuration. Preflight rejects private hosts in frontend assets. The deployment builds named images, waits for services and database migration, checks readiness and runs a Playwright journey using a fresh fictional account. The browser both creates a job and checks settlement. Look under `tmp/deployment-v2a/` for the resulting local artifacts.

The default deployment is a simulation. Check `http://127.0.0.1:8080/health/ready`, open `http://127.0.0.1:8080`, and inspect `docker compose ps` and `docker compose logs --tail 20 probe inbox`. Preserve the selected image tag by exporting `VERSION=v2a` for subsequent Compose invocations. In PowerShell use `$env:VERSION='v2a'`. The Python wrapper sets it only in its own process. It reads the browser port from the process environment, so export `PORT` there when overriding the default. The monitoring ports default to 3000, 9090 and 9093. Use `docker compose stop` to pause this project without deleting volumes. Restart with the same environment and `docker compose start`.

For enhanced local operation follow [the private AI guide](../ai.md). Set `COMPOSE_PROFILES=ai`, `AI_ENABLED=true` and the private model credential in the current process when using the versioned deployment wrapper for AI. Keep these settings consistent throughout deployment and rollback. Verify an actual AI workflow separately. The automated deployment smoke exercises simulation. The public production profile is intentionally unsupported. It needs a separately verified TLS ingress, secure session and proxy configuration, a protected monitoring plane and an external notification route.

## Upgrade and rollback

1. Record the good tag and its image IDs. Retain its checkout, infrastructure configuration and images. Do not overwrite release tags. Announce a maintenance window. Stop new submissions including the synthetic probe, allow current work to drain and account for held drafts. Back up PostgreSQL before changing the schema.
2. For a compatible release, run `python scripts/deploy.py v2b`. Inspect `docker compose logs migrate`, verify the health endpoint, check the browser evidence and confirm both worker and reconciler heartbeats. Review the outstanding reservations and recent failure counts. The smoke creates real synthetic data. A failed command requires operator intervention.
3. For a broken release with a compatible v2 database, return to the known-good checkout. Keep the database, Redis and monitoring services running. Run `python scripts/deploy.py v2a --rollback` with the original profile. The wrapper checks the installed schema version, local images and runtime trigger guard before replacing the versioned application services. It skips old migration code. Set the shell's `VERSION` to the restored tag. Check the old UI, a previous job and its ledger, the new browser journey, and alert resolution. Service replacement can cause temporary downtime.
4. A v1 writer and v2 database are incompatible. Never mix their workers and APIs. For incompatible changes, drain and stop all writers before migration. On failure, preserve the failed state and restore the matching backup to an isolated database first. Account for all work accepted after that backup before cutover. The wrapper does not downgrade schemas or restore data. Do not relaunch the old migration against a newer database.

## Backup and read-only validation

The following commands copy a consistent custom-format dump to an operator-controlled location, then demonstrate restoration into a separate, unused database on the same isolated cluster. Choose unique names for each run, check exit codes and stop on error. For an off-host recovery provision the same roles and grants first. Store dumps encrypted outside the checkout. Dumps include private job assets and session digests. Never add them to the evidence package.

```sh
docker compose exec -T db pg_dump -U postgres -d securegen -Fc -f /tmp/assessment.dump
docker compose cp db:/tmp/assessment.dump ../assessment.dump
docker compose exec -T db createdb -U postgres sgclean_verify
docker compose exec -T db pg_restore -U postgres --exit-on-error --single-transaction -d sgclean_verify /tmp/assessment.dump
docker compose exec -T db psql -U postgres -d sgclean_verify -c "select count(*) as invalid_balances from balances where funded <> available + consumed + reserved or least(reserved,consumed,available)<0"
```

Expect zero invalid balances. Compare selected job IDs, outcomes, reservation and settlement counts against the source. An existing restore target must be left untouched. A disaster cutover also needs a fresh isolated queue, reconciliation of outstanding jobs, session revocation and renewed end-to-end tests before accepting traffic. Retire test copies under the operator's retention policy. This exercise verified a database read-back, not full disaster recovery.

## Verification record

The independent project `sgclean` used a clean index export, separate volumes and process variables `COMPOSE_PROJECT_NAME=sgclean`, `PORT=18080`, `PROM_PORT=19090`, `GRAFANA_PORT=13000`, `ALERT_PORT=19093`. Dependencies and images could use local caches. The local assessment never exposed PostgreSQL or Redis on the host.

- [Release evidence](../evidence/rollback-release.txt) captures the clean browser journey and the operator's version checks. The forward rehearsal changes only the disposable copy's HTML title so the edge image can be distinguished after rollback.
- [Restore evidence](../evidence/rollback-database.txt) compares the original successful job with a separate restored database. Both show a single hold and debit and zero invalid balances.
- [Reconciler drill](../evidence/rollback-alert.jsonl) records a deliberate stop and restart of only the isolated reconciler. The API remained ready throughout the samples. The heartbeat dropped to zero and the inbox received firing and resolved notifications. Readiness by itself cannot establish that work is being published.
