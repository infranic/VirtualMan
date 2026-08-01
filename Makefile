.PHONY: check skill-check test compose-check

PYTHON ?= python3

check: skill-check test compose-check

skill-check:
	$(PYTHON) scripts/validate_skill.py skills/create-digital-human-video
	$(PYTHON) skills/create-digital-human-video/scripts/render.py --help >/dev/null
	$(PYTHON) skills/create-digital-human-video/scripts/validate_output.py --help >/dev/null

test:
	$(PYTHON) -m pytest -q

compose-check:
	docker compose --env-file services/duix-gateway/.env.example -f services/duix-gateway/docker-compose.yml config -q
