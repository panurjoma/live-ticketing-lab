# Copilot instructions for live-ticketing-lab

This repo is an interview-preparation lab: a local ticket-booking system for a sold-out sale. Read `README.md`, `docs/HANDOFF.md` and `docs/IMPLEMENTATION_PLAN.md` for context. Work is split into small GitHub issues (#2 to #44); each pull request implements exactly one issue.

## Rules
- Python 3.12, FastAPI, managed with uv. Lint with ruff, type-check with mypy.
- Hexagonal architecture in every service: `domain/` (pure Python, no framework, database or Kafka imports), `application/` (use cases), `adapters/` (HTTP, SQL, Kafka, HTTP clients). Ports are `typing.Protocol` classes in `domain/` or `application/`.
- Write the test first. Unit tests for the domain need no containers; integration tests use the Compose services and are marked `@pytest.mark.integration`.
- Keep diffs small and scoped to the issue. Do not implement later issues early, and do not "fix" code that an issue marks as deliberately naive (for example the reservation in #8, fixed in #15).
- SQL is written by hand (psycopg 3 for PostgreSQL and CockroachDB), not through an ORM, so queries and plans stay visible.
- CockroachDB transactions must retry on SQLSTATE `40001`.
- Kafka messages are keyed by `concert_id` unless the issue says otherwise. Consumers must be idempotent.
- Every service emits OpenTelemetry traces and metrics, and propagates `traceparent` through HTTP, the outbox row and Kafka headers.
- Configuration comes from environment variables; defaults match `infra/compose.yaml`.
- When a change teaches a concept, add or update a short note in `docs/concepts/`.
