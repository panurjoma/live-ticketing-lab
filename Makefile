.PHONY: test lint up down

test:
	uv run pytest

lint:
	uv run ruff check .
	uv run ruff format --check .
	uv run mypy services

up:
	docker compose -f infra/compose.yaml up -d --build

down:
	docker compose -f infra/compose.yaml down
