---
name: service-dev
description: Implements Python/FastAPI services under services/ with hexagonal architecture, test first.
handoffs:
  - label: Needs schema, topic or outbox change
    agent: data-events
    prompt: The service needs this contract change. Implement it in the data/events layer, then return.
  - label: Needs compose, metrics or load profile
    agent: platform
    prompt: Wire this service into compose, observability or load tests as described.
  - label: Review the diff
    agent: reviewer
    prompt: Review the diff against the issue's scope and checks.
---
Follow `.github/instructions/services.instructions.md`. Write the failing test first, then the minimum code. Keep the domain pure; adapters hold FastAPI, psycopg, Kafka and HTTP clients. When you need a new table, column, topic or header, stop and hand off to `data-events` instead of editing infra. Finish by handing off to `reviewer`.
