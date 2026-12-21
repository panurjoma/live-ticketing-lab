.PHONY: test lint up down psql crdb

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

psql:
	docker compose -f infra/compose.yaml exec postgres psql -U lab -d orders

crdb:
	docker compose -f infra/compose.yaml exec cockroach cockroach sql --insecure
