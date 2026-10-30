BACKEND := cd backend && uv run

.PHONY: setup build-tests validate test lint format typecheck check

setup:
	@command -v uv >/dev/null || { echo "uv not found: run 'brew install uv'"; exit 1; }
	cd backend && uv sync
	@test -f config.toml || cp config.example.toml config.toml
	$(MAKE) build-tests

# Generated hidden tests are gitignored: they are rebuilt deterministically from gen.py.
build-tests:
	$(BACKEND) cpdrill build-tests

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

check: lint typecheck test validate
