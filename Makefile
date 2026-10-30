BACKEND := cd backend && uv run
FRONTEND := cd frontend && npm run --silent
SERVE := uvicorn cpdrill.main:create_app --factory --host 127.0.0.1 --port 8000
OPENAPI := import json; from cpdrill.main import create_app; \
	print(json.dumps(create_app(frontend=None).openapi(), indent=1))

.PHONY: setup dev run build build-tests api-types validate test lint format typecheck \
	frontend-check check

setup:
	@command -v uv >/dev/null || { echo "uv not found: run 'brew install uv'"; exit 1; }
	cd backend && uv sync
	cd frontend && npm ci
	@test -f config.toml || cp config.example.toml config.toml
	$(MAKE) build-tests

# Backend on :8000 with reload, Vite on :5173 (proxies /api). Open http://127.0.0.1:5173.
dev:
	@trap 'kill 0' INT TERM EXIT; \
	($(BACKEND) $(SERVE) --reload --reload-dir cpdrill) & \
	($(FRONTEND) dev) & \
	wait

# FastAPI serves the built frontend. Open http://127.0.0.1:8000.
run: build
	$(BACKEND) $(SERVE)

build:
	$(FRONTEND) build

# Generated hidden tests are gitignored: they are rebuilt deterministically from gen.py.
build-tests:
	$(BACKEND) cpdrill build-tests

# Regenerate the frontend's API types from the backend's Pydantic views.
api-types:
	$(BACKEND) python -c '$(OPENAPI)' > ../frontend/openapi.json
	$(FRONTEND) api-types

validate:
	$(BACKEND) cpdrill validate

test:
	$(BACKEND) pytest

lint:
	$(BACKEND) ruff check . && uv run ruff format --check .

format:
	$(BACKEND) ruff check --fix . && uv run ruff format .

typecheck:
	$(BACKEND) mypy

frontend-check: api-types
	$(FRONTEND) typecheck && npm run --silent lint && npm run --silent test

check: lint typecheck test frontend-check validate
