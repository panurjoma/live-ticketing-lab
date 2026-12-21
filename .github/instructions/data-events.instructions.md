---
applyTo: "infra/postgres/**,infra/cockroach/**,infra/kafka/**,infra/debezium/**,**/*.sql,**/adapters/**"
---
# Data and events standards
- Schema changes are forward-only, versioned migration files; never edit an applied migration.
- CockroachDB (SERIALIZABLE): every transaction wrapper retries SQLSTATE `40001` with backoff; keep transactions short; avoid sequential-key hot ranges (UUIDs or hash-sharded indexes).
- PostgreSQL: orders and `outbox` are written in one transaction; outbox columns match the Debezium outbox router (`aggregatetype`, `aggregateid`, `type`, `payload`) plus trace context. `wal_level=logical`; monitor replication slot lag. Index from the query pattern and prove it with `EXPLAIN (ANALYZE, BUFFERS)`.
- Debezium: outbox event router (EventRouter SMT), connector config committed as JSON, `REPLICA IDENTITY` choice documented (TOAST trade-off).
- Kafka: topic names `<domain>.events`; key `concert_id`; producers use `acks=all` and idempotence; `min.insync.replicas` set deliberately; compacted topics delete with tombstones.
- Event contracts: versioned JSON with `event_id` (UUID), `event_type`, `occurred_at` (UTC ISO-8601), `schema_version`; additive changes only.
- Consumers: at-least-once and idempotent by `event_id`/`order_id`, commit offsets after processing, dead-letter topic for poison messages, bounded batches for backpressure.
- Never write to Kafka directly from the booking path (dual write); events come from the outbox.
