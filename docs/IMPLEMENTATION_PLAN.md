# Implementation plan: sold-out ticket sale (use case 1)

A local lab that runs a sold-out on-sale end to end: a popular concert opens, thousands of simulated buyers arrive at once, and the system must never oversell, never charge twice, and keep availability, notifications and analytics flowing. The reference diagram is [`docs/reference-architecture.png`](reference-architecture.png). Third-party vendors are replaced by components we own (Cloudflare becomes our own waiting room, the payment provider becomes a mock with configurable latency and failures).

Stack: Python 3.12 (FastAPI, tests first, hexagonal layout), CockroachDB, PostgreSQL, Kafka (KRaft) with Kafka Connect + Debezium, Spark, Airflow, Locust, OpenTelemetry + Prometheus + Grafana + Tempo + Loki. Everything runs with Docker Compose on a laptop.

## 1. How I read the diagram

| Layer | Component | What it does here | Concepts it trains |
|---|---|---|---|
| Purchase | Users | Locust buyers (normal, spike, abusive) and a small web page | Clickstream source, load |
| Purchase | Waiting room (replaces Cloudflare) | Issues a signed, ordered queue token; admits N buyers per second into the sale; admission rate drops when downstream lag rises | Waiting room, backpressure |
| Purchase | API gateway | Token-bucket rate limiting per user and per IP, checks the admission token, propagates trace context | Rate limiting |
| Purchase | Booking service | Holds a seat, calls payment with an idempotency key, confirms or compensates | Idempotency keys, payment timeouts and compensation, optimistic locking |
| Purchase | CockroachDB | Seat inventory and reservations (holds with expiry); the last ticket is reserved exactly once by a serializable transaction | Atomic coordination, durable storage, SQL rows to replicated ranges, hot ranges |
| Purchase | Payment provider (mock) | Slow, failing and duplicate-reply modes; honours idempotency keys | Payment timeouts, idempotency |
| Events | PostgreSQL | Orders plus an `outbox` table written in one transaction; read model `bookings by user, newest first` | Transactional outbox, B-tree index `(user_id, created_at DESC)`, query plans under load, TOASTed columns, physical vs logical rows |
| Events | Debezium | Streams outbox rows from the PostgreSQL WAL into Kafka (outbox event router) | Change data capture, outbox scaling, replication slots |
| Events | Clickstream collector | Small HTTP endpoint that batches page and click events into Kafka | Clickstream, backpressure |
| Events | Kafka | `orders.events` and `clicks.events` (keyed by `concert_id`), plus compacted `concert.availability` | Partition keys, hot partitions, compacted topic, tombstones |
| Events | Availability projection | Consumes order events, writes the latest seat count per concert to the compacted topic; the API reads it for "x seats left" | Async projection, compaction, tombstones when a concert ends |
| Events | Notifications | Consumes order events only; idempotent per `order_id` | At-least-once delivery, dedup |
| Events | Analytics store | Kafka sink to Parquet files in a local data lake (MinIO, S3-compatible) | Durable storage |
| Analytics | Airflow | Schedules the nightly job | Batch orchestration |
| Analytics | Apache Spark | Joins sales and clicks: conversion per concert, sell-out time, funnel drop-off | Batch aggregation |
| Analytics | Daily reports | Parquet/CSV report and a Grafana panel | Reporting |

### Design points to raise in the interview

1. **Two databases means no single transaction.** The diagram reserves in CockroachDB and writes the order and outbox in PostgreSQL. A crash between the two leaves a hold without an order. The plan handles it as a small saga: the hold has an expiry, the order is written only after payment succeeds, and a sweeper releases expired holds and refunds orphan payments. The simpler alternative (everything in one database, using CockroachDB changefeeds instead of Debezium) is documented as a decision record.
2. **The arrow from the booking service straight to Kafka is a dual write.** Availability updates come from the outbox stream instead, so Kafka never sees a change the database did not commit.
3. **`concert_id` as the key gives per-concert ordering but makes the sold-out concert a hot partition.** We measure it, then compare options (more partitions don't help one key; splitting seat inventory into buckets in CockroachDB does help the write side).

## 2. Concept checklist

Each concept gets code, a test or a drill, and a short note in `docs/concepts/`.

- [ ] Waiting room (our own, replacing Cloudflare) with admission tokens
- [ ] Rate limiting (token bucket in the gateway, 429 with `Retry-After`)
- [ ] Backpressure (waiting room admission tied to consumer lag; bounded batches in the collector)
- [ ] Idempotency keys (client key, stored with request hash and result; same key returns the same answer)
- [ ] Payment timeouts and compensation (hold expiry, retries with the same key, release and refund)
- [ ] Atomic coordination: reserve the last ticket once (serializable transaction in CockroachDB, retry on 40001)
- [ ] Optimistic locking (`version` column on inventory, compare-and-set; compared with `SELECT ... FOR UPDATE`)
- [ ] Durable storage (Cockroach replication factor, Postgres WAL, Kafka `acks=all`, `min.insync.replicas`)
- [ ] CockroachDB: SQL rows mapped to key-value pairs in replicated ranges; hot range under the on-sale
- [ ] Physically vs logically stored rows (Postgres heap tuples, MVCC dead tuples, `ctid`, HOT updates, vacuum; Cockroach KV encoding)
- [ ] TOASTed columns (large JSON payload on orders/outbox; why Debezium omits unchanged TOAST values; `REPLICA IDENTITY FULL` trade-off)
- [ ] Indexing techniques from the query pattern (bookings by user, newest first: `(user_id, created_at DESC)`, covering and partial indexes)
- [ ] Query plans under load (`EXPLAIN (ANALYZE, BUFFERS)` before and after, `pg_stat_statements`, seeded with millions of rows)
- [ ] Transactional outbox and outbox scaling (Debezium outbox router, outbox cleanup, partitioned outbox table, throughput test)
- [ ] Debezium / CDC (replication slot, initial snapshot, slot lag alert when the connector stops)
- [ ] Sink connectors and SMTs (catalog replica via JDBC sink, `ExtractNewRecordState`, `Filter` with `RecordIsTombstone`, `RegexRouter`, dead-letter topic)
- [ ] Partition keys and hot partitions (`concert_id` key, per-partition lag panel during the spike)
- [ ] Compacted topic (`concert.availability`, `cleanup.policy=compact`)
- [ ] Tombstones (null value deletes a concert from the compacted topic; Debezium delete tombstones)
- [ ] Clickstream (collector, schema, joins with sales)
- [ ] Airflow batch job and Apache Spark (nightly sales + clicks aggregation into daily reports)
- [ ] Observability across all of it (one trace from waiting room to notification; dashboards for latency, errors, lag, slot size)

## 3. Milestones

Each milestone is one branch and one pull request, tests first.

| # | Milestone | Done when |
|---|---|---|
| 0 | Repo skeleton | Compose file, Makefile, hexagonal service layout, CI with lint and tests; observability stack up (OTel collector, Prometheus, Grafana, Tempo, Loki) |
| 1 | One purchase end to end | Buyer reserves, pays (mock), order and outbox committed, Debezium publishes, notification logged; one trace in Tempo; first Grafana dashboard (latency, errors, throughput) |
| 2 | Correct under contention | Concurrency test: 5,000 buyers, 300 seats, exactly 300 sold; idempotency and payment-timeout tests pass |
| 2b | CDC sinks (#53 to #56) | Table CDC on `orders`, catalog replica in a separate PostgreSQL database via the Debezium JDBC sink, SMT chain (unwrap, drop tombstones, route), sink dead-letter topic. Based on Fever's CDC posts |
| 3 | Protect the front door + web page | Waiting room, gateway rate limiting, backpressure from consumer lag; Locust spike profile; small web page (concert list, waiting room queue position, live seats left, buy) |
| 4 | Events and availability | Compacted availability topic, tombstones, clickstream collector fed by the web page, hot-partition drill; dashboard panels for consumer lag per partition and replication slot size |
| 5 | Database depth | Seeded data, index and query-plan drill, TOAST and Debezium drill, physical vs logical rows notes, Cockroach ranges |
| 6 | Analytics | Parquet sink, Spark job, Airflow DAG, daily report |
| 7 | Drills and decision records | Three "break it, fix it" scenarios with a one-page decision record each |

## 4. Repo layout

```
services/
  waiting_room/   gateway/   booking/   payment_mock/
  availability_projection/   notifications/   clickstream_collector/
infra/
  compose.yaml   debezium/   kafka/   cockroach/   postgres/
analytics/
  spark_jobs/   airflow/dags/
load/            locust profiles
observability/   grafana dashboards, otel collector config
docs/
  reference-architecture.png   concepts/   decisions/
```

## 5. Drills for the system-design part

- Finance: "Some customers were charged twice." (idempotency keys, payment retries)
- Organiser: "We sold 312 seats for a 300-seat room." (atomic coordination, optimistic locking)
- Support: "Buyers pay and the ticket arrives 10 minutes later." (hot partition, consumer lag, backpressure)
- Operations: "The database disk is filling up." (stalled replication slot)
- Product: "The calendar shows seats that are already gone." (projection lag, compaction)


Branch: [`1-implementation-plan`](https://github.com/panurjoma/live-ticketing-lab/tree/1-implementation-plan)


---
_Generated by [Claude Code](https://claude.ai/code)_
