# Copilot instructions for live-ticketing-lab

This repo is an interview-preparation lab: a local ticket-booking system for a sold-out sale. Read `README.md`, `docs/HANDOFF.md` and `docs/IMPLEMENTATION_PLAN.md` for context. Work is split into small GitHub issues (#2 to #44); each pull request implements exactly one issue.

## Rules
- Only one pull request open and one working branch at a time, to avoid divergence. Merge the open PR, then branch the next issue from an up-to-date `main`. A PR uses `Closes #N` only for its own step issue; the plan index #1 is referenced with `Refs #1`.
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

## Agents and handoffs
Diagram: `docs/AGENTS.md`.

Custom agents live in `.github/agents/`. Start with `router`: it reads the issue, picks the agent by the paths the issue touches, and hands off. Path-scoped standards live in `.github/instructions/` and load automatically by file path.

| Touching | Agent | Standards file |
|---|---|---|
| Any new issue (entry point) | `router` | - |
| `services/**` | `service-dev` | `services.instructions.md` |
| `infra/postgres`, `infra/cockroach`, `infra/kafka`, `infra/debezium`, SQL, outbox, consumers | `data-events` | `data-events.instructions.md` |
| `analytics/**` | `analytics` | `analytics.instructions.md` |
| `infra/compose.yaml`, `observability/**`, `load/**`, CI | `platform` | `platform.instructions.md` |
| Any finished diff | `reviewer` | - |

Handoff rules:
- One issue = one agent at a time. If the work crosses a boundary (for example a service needs a new outbox column), finish the current layer, then hand off with the contract (table, topic, schema, header) stated explicitly.
- Contracts between layers are the only shared surface: SQL schema, Kafka topic and key, event schema, HTTP API, `traceparent` propagation. Change them only in the owning agent's area.
- Always end with `reviewer`, which checks the diff against the issue's "How to check it" and flags out-of-scope changes.
- Design questions (trade-offs, decision records) stay with the agent owning the area and are written to `docs/decisions/`.
- Every pull request updates the "Where things stand" section of `docs/HANDOFF.md` (status table, next step, plan changes), so any agent can take over from the latest state.
- One issue at a time: branch from `main`, and do not start the next issue until the previous pull request is merged.
