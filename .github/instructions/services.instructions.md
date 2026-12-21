---
applyTo: "services/**"
---
# Service standards
- Python 3.12, FastAPI, `uv`, ruff, mypy (strict on `domain/` and `application/`), pytest.
- Hexagonal: `domain/` pure (entities, value objects, domain errors); `application/` use cases; `adapters/` for HTTP, SQL, Kafka and clients. Ports are `typing.Protocol`. Dependencies point inward only; wire them in one composition root.
- Patterns where they pay off: repository, unit of work, saga/compensation, outbox. No ORM; hand-written SQL with psycopg 3.
- HTTP APIs: typed Pydantic models, RFC 9457 problem-details errors, `Idempotency-Key` header on unsafe operations, `429` with `Retry-After` for rate limits, versioned paths (`/v1`).
- Idempotency: store key + request hash + result. Same key and hash returns the same answer; same key with a different hash is rejected (`422`).
- Outbound calls always have timeouts and bounded retries with jitter; retries reuse the same idempotency key.
- Observability (OpenTelemetry): one span per use case, structured JSON logs with `trace_id`, RED metrics, `traceparent` through HTTP, the outbox row and Kafka headers.
- Configuration via environment variables (12-factor); no secrets in code.
- Tests: domain unit tests without containers; integration tests marked `@pytest.mark.integration`; concurrency tests use real threads or async tasks against real databases.
