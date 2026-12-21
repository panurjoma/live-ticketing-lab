# live-ticketing-lab

A local lab that simulates a **sold-out ticket sale**: a concert with 300 seats goes on sale and 5,000 simulated buyers arrive at once. The system must never oversell, never charge anyone twice, and keep seat counts, ticket notifications and daily reports flowing.

It is built step by step to practise backend and system-design fundamentals: concurrency, transactional outbox, change data capture (CDC), Kafka, databases in depth, analytics and observability.

## Why this exists

This is interview preparation for a **Staff Software Engineer** role at **Fever** (feverup.com), a Madrid-based live-entertainment platform that helps people discover and book experiences, concerts and events, and runs many of its own. The third-round interview is a 2-hour team session with a Python coding exercise and a system-design discussion of an existing, imperfect live-events platform. This lab recreates that kind of platform so every concept can be built, broken and fixed by hand. More context is in [docs/HANDOFF.md](docs/HANDOFF.md#context).

![Reference architecture](docs/reference-architecture.png)

## Status

Planning is done; no application code yet. Work starts at [#2](../../issues/2). See [docs/HANDOFF.md](docs/HANDOFF.md) for where things stand and how to continue.

## Architecture at a glance

| Layer | Components | What it practises |
|---|---|---|
| Purchase | Waiting room, API gateway, booking service, CockroachDB, payment mock | Waiting room, rate limiting, atomic coordination, optimistic locking, idempotency keys, payment timeouts and compensation |
| Events | PostgreSQL (orders + outbox), Debezium, Kafka, availability projection, notifications, clickstream collector | Transactional outbox, CDC, partition keys, hot partitions, compacted topics, tombstones, backpressure |
| Analytics | Parquet in MinIO, Apache Spark, Airflow, daily report | Batch processing, backfills |
| Across all | OpenTelemetry, Prometheus, Grafana, Tempo, Loki | Tracing a purchase end to end, lag and slot-size alerts |

Third-party vendors from the diagram are replaced by components in this repo: Cloudflare's waiting room becomes `services/waiting_room`, the payment provider becomes `services/payment_mock`.

## Stack

Python 3.12 with FastAPI (hexagonal layout, tests first), CockroachDB, PostgreSQL, Kafka (KRaft) with Kafka Connect and Debezium, Redis (rate limiter state), MinIO, Apache Spark, Airflow, Locust, OpenTelemetry with the Grafana stack. Everything runs with Docker Compose.

## Getting started

Requirements: Docker with Compose v2, Python 3.12, [uv](https://docs.astral.sh/uv/), `make`. Allow Docker about 8 GB of memory once Kafka, Spark and Airflow are running.

These commands are created by issues #2 to #6:

```bash
make up          # start infrastructure and services
make test        # unit and integration tests
make lint        # ruff + mypy
make connectors  # register Debezium connectors
make load-spike  # Locust spike profile
make down        # stop everything
```

Grafana: http://localhost:3000 · Kafka UI: http://localhost:8080 · CockroachDB console: http://localhost:8081 (ports are set in `infra/compose.yaml`).

## How the work is organised

- [Issue #1](../../issues/1) holds the full plan and an index of all steps.
- Issues #2 to #44 are small steps, grouped into 8 GitHub milestones (M0 to M7). Each has a goal, what changes, concepts, how it connects to the rest, how to check it, and one interview question.
- One issue = one branch `<issue>-<short-name>` = one small pull request.

| Milestone | Issues |
|---|---|
| M0 Skeleton | #2 to #6 |
| M1 One purchase end to end | #7 to #13 |
| M2 Correct under contention | #14 to #19 |
| M3 Front door and web page | #20 to #24 |
| M4 Events and availability | #25 to #29 |
| M5 Database depth | #30 to #35 |
| M6 Analytics | #36 to #39 |
| M7 Drills and decision records | #40 to #44 |

## Repo layout (target)

```
services/        waiting_room, gateway, booking, payment_mock,
                 availability_projection, notifications, clickstream_collector
infra/           compose.yaml, debezium/, kafka/, cockroach/, postgres/
analytics/       spark_jobs/, airflow/dags/
load/            Locust profiles
observability/   Grafana dashboards, OpenTelemetry collector config
docs/            IMPLEMENTATION_PLAN.md, HANDOFF.md, concepts/, decisions/
```

## Documentation

- [docs/IMPLEMENTATION_PLAN.md](docs/IMPLEMENTATION_PLAN.md): the plan and how the diagram was interpreted
- [docs/HANDOFF.md](docs/HANDOFF.md): current state, decisions, conventions and tips for continuing
- `docs/concepts/`: one short note per concept (written as the steps are done)
- `docs/decisions/`: one-page decision records from the drills
