.PHONY: test lint test-integration seed up down psql crdb

test:
	uv run pytest

test-integration:
	uv run pytest -m integration

seed:
	docker compose -f infra/compose.yaml exec -T cockroach cockroach sql --insecure < infra/seed.sql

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
