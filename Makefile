PYTHON ?= python
COMPOSE = docker compose
.PHONY: setup up down migrate seed test integration-test e2e load-test logs health verify backup security-scan ai-health ai-test ai-vision-test ai-e2e render-test
setup:
	$(PYTHON) scripts/setup.py
	$(PYTHON) -m pip install -r tests/tools.lock
	$(PYTHON) -m playwright install chromium
up:
	$(COMPOSE) build
	$(COMPOSE) up -d --wait
down:
	$(COMPOSE) --profile ai stop
migrate:
	$(COMPOSE) run --rm migrate
seed:
	$(PYTHON) tests/browser.py
test:
	$(COMPOSE) run --rm --no-deps api python -m scripts.test_ai_safety
integration-test:
	$(PYTHON) -m backend.verify
e2e:
	$(PYTHON) tests/browser.py
load-test:
	pwsh -File scripts/wave.ps1 baseline
logs:
	$(COMPOSE) --profile ai logs --tail 30 api worker reconcile probe inbox
health:
	$(PYTHON) -c "import urllib.request as u;print(u.urlopen('http://127.0.0.1:8080/health/ready', timeout=5).read())"
verify: health test integration-test e2e
backup:
	$(COMPOSE) exec -T db pg_dump -Fc -U postgres -d securegen -f /tmp/securegen.dump
	$(COMPOSE) cp db:/tmp/securegen.dump securegen.dump
security-scan:
	$(PYTHON) tests/controls.py
	$(PYTHON) scripts/preflight.py
	docker run --rm -v "$(CURDIR):/repo:ro" zricethezav/gitleaks:v8.28.0 git --redact /repo
ai-health:
	$(COMPOSE) exec -T aiworker python -m scripts.verify_lmstudio
ai-test:
	$(COMPOSE) exec -T aiworker python -m scripts.test_ai_generation
	$(COMPOSE) exec -T aiworker python -m scripts.test_storyboard
ai-vision-test:
	$(COMPOSE) exec -T aiworker python -m scripts.test_vision_inference
ai-e2e:
	$(COMPOSE) exec -T aiworker python -m scripts.verify_ai_pipeline
render-test:
	$(COMPOSE) exec -T aiworker python -m scripts.test_video_rendering
