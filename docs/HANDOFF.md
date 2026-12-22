# Handoff

Started on 21 December 2026. **Keep this file current: every pull request updates "Where things stand" so any agent or person can take over from the latest state.**

## Context

### The company
**Fever** is a Madrid-based platform for live entertainment. It helps people discover events and book tickets in a personalised way, connects audiences with creators and venues, and also produces its own experiences (for example candlelight concerts and immersive exhibitions). It sells tickets for very popular events, so sudden traffic spikes and sold-out sales are a normal part of the business.

Its engineering blog on Medium ([fever-engineering](https://medium.com/fever-engineering)) describes the problems this lab focuses on:
- [Implementing Change Data Capture in practice, Part 1](https://medium.com/fever-engineering/implementing-change-data-capture-in-practice-part-1-38259260d9a2) and [Part 2](https://medium.com/fever-engineering/implementing-change-data-capture-in-practice-part-2-89e6b8d4fdd): moving from batch jobs and materialised views to CDC with Debezium; replica identity, TOAST, tombstones, snapshots.
- [Transactional outbox, Part 2](https://medium.com/fever-engineering/enhancing-inter-service-communication-the-transactional-outbox-pattern-solution-part-2-5ef97402592b): outbox with Debezium, and the problem of low-priority events delaying purchase confirmations.

The articles date from 2023 to 2024, so some of these problems may be solved by now. They are good questions to ask.

### The role
Staff Software Engineer (backend). The posting stresses: relational databases and SQL "to their limits", high concurrency and request volume, Kafka or RabbitMQ, test-driven development and design patterns, DDD and hexagonal architecture, observability (Datadog or similar), and technical leadership. At Staff level each fix should come with its trade-off, rollout plan and effect on other teams.

### The interview
Third round, Wednesday 23 December 2026, 11:00 to 13:00 (Europe/Madrid time), with two engineers from the team. One of them wrote the CDC articles above, so expect depth on CDC and the outbox.
- **Coding, about 30 minutes, Python, in GitHub Codespaces.** Either implement a small method with a focus on logic, or a refactoring exercise judged on clean code. Practise both.
- **System design.** A fictional live-events platform that already exists, with stakeholder feedback. Find design issues and their root causes, and argue trade-offs. A whiteboard such as Excalidraw is fine.
- **What they value:** the simplest solution that could work, thinking out loud, and fundamentals: indexing, async messaging, caching, observability, scaling.

### Why this project
Option 1 of four considered: the **sold-out sale**, plus the live-availability side of the CDC option. It covers both patterns Fever has written about (outbox and CDC) and produces a working system to criticise, which is what the design round asks for. The reference diagram (`docs/reference-architecture.png`) was drawn by the repo owner. Third-party vendors are replaced by our own components.

## Where things stand

_Last updated: 22 December 2026, with the pull request for #6._

**Rule: one issue at a time.** Each issue gets one branch from `main` and one pull request. The next issue starts only after the previous pull request is merged. No stacked branches.

| Issue | Status |
|---|---|
| #1 plan and index | Open (it is the index) |
| #2 repo layout, #3 CI, #4 PostgreSQL + CockroachDB, #5 Kafka + Connect + UI | Merged |
| #6 observability stack | **In review** on branch `6-observability-stack` |
| #7 onwards | Not started |

**Next step after #6 merges:** [#7 booking domain model](../../../issues/7), on a new branch `7-<short-name>` from `main`.

**Plan changes since the start:**
- 22 Dec: added milestone **M2b CDC sinks** (#53 table CDC, #54 catalog replica via the Debezium JDBC sink, #55 SMT chain, #56 sink dead-letter topic), ordered after M2 and before M3. Lean scope chosen: no extra warehouse; M6 stays Parquet + Spark. #31 now runs on the catalog replica; #34 also covers the TOAST trigger fix in the replica.

**Stale branches to delete on GitHub** (closed pull requests #50 to #52, stacked work that was dropped): `6-observability`, `7-domain`, `8-reserve`. Their diffs can be reused when those issues come up.

**Local run notes:**
- `make up` starts everything; Grafana on http://localhost:3000 (no login), Prometheus :9090, Tempo :3200, Loki :3100, Kafka UI :8080, Connect :8083, CockroachDB console :8081.
- Loki uses `observability/loki.yaml` (the image's bundled config with data under `/loki`), so logs survive container recreation.
- Booking exports telemetry only when `OTEL_EXPORTER_OTLP_ENDPOINT` is set (Compose sets it), so unit tests need no collector.

## Suggested order with the time left

The interview is on 23 December, so not everything fits. Priority:
1. **M0 and M1 (#2 to #13):** one purchase working end to end with a trace. This is the base for everything.
2. **M2 (#14 to #19):** concurrency, idempotency and compensation. Most likely to come up.
3. **M2b (#53 to #56) and #25, #28, #29, #34:** CDC sinks and SMTs, projection, hot partition, outbox scaling, TOAST. These are the CDC and outbox topics.
4. **Drills #40 to #44:** even without full code, write the decision records as answers to practise.
5. Cut if short: M6 analytics, #35 CockroachDB three-node cluster, #23 web page.

## Working method

- One issue = one branch `<issue>-<short-name>` from `main` = one pull request with a small diff. Reference the issue (`Closes #N`). Do not start the next issue until the pull request is merged.
- Every pull request updates "Where things stand" in this file.
- Write the test first. Several steps are deliberately broken first (#8 naive reservation, proven wrong by #14, fixed by #15). Keep that order so the problem is visible before the solution.
- After each step, answer the issue's interview question out loud, then add a short note to `docs/concepts/`.
- Drills end with a one-page record in `docs/decisions/`: context, options, choice, rollout, rollback.

## Key design decisions

| Decision | Reason |
|---|---|
| Python, FastAPI, hexagonal layout | Matches the interview language and the role's DDD and hexagonal focus. The domain has no framework imports. |
| CockroachDB for seats and reservations, PostgreSQL for orders and outbox | Follows the diagram. It also gives a real two-database consistency problem to discuss. |
| Saga with hold expiry, not a distributed transaction | Two databases cannot share one transaction. Holds expire and a sweeper compensates (#19). |
| Availability built from the outbox stream | The diagram's direct booking-to-Kafka arrow is a dual write; the projection reads `orders.events` instead (#25). |
| Kafka key `concert_id` | Gives per-concert ordering. Its cost (a hot partition for the sold-out concert) is studied in #28. |
| Redis for rate-limiter state | Not in the diagram; the limiter needs state shared across gateway instances. |
| Plain HTML and JavaScript web page | Saves time; Locust simulates the crowd. Angular was considered and dropped. |
| MinIO with Parquet as the analytics store | Local stand-in for a cloud data lake. |
| Catalog replica in its own PostgreSQL via a JDBC sink (M2b) | Mirrors Fever's core-to-catalog CDC replication; read traffic leaves the primary. No separate warehouse, to keep scope lean. |
| OpenTelemetry collector in front of Prometheus, Tempo and Loki | Services speak one protocol (OTLP); the backends can change (for example to Datadog) without touching code. |

## Known design flaws to raise in the interview

1. Reservation (CockroachDB) and order (PostgreSQL) cannot be one transaction. Handled with a saga.
2. The direct arrow from the booking service to Kafka is a dual write.
3. Keying by `concert_id` makes the sold-out concert a hot partition.

## Pitfalls to expect

- **Debezium needs `wal_level=logical`** on PostgreSQL, and a stopped connector keeps its replication slot, which retains WAL until the disk fills (#43 drill).
- **CockroachDB runs at SERIALIZABLE isolation.** Transactions can fail with SQLSTATE `40001` and must be retried by the client.
- **The Debezium outbox event router** expects specific column names (`aggregatetype`, `aggregateid`, `type`, `payload`) unless configured otherwise. Check the docs for the Debezium version used.
- **Unchanged TOASTed columns** arrive as `__debezium_unavailable_value` unless `REPLICA IDENTITY FULL` is set (#34).
- **Compaction is lazy.** To see it locally, lower `segment.ms`, `min.cleanable.dirty.ratio` and `delete.retention.ms` on the topic (#26).
- **Memory.** Kafka, Connect, two databases, Spark and Airflow together need about 8 GB for Docker. Start only what a step needs (Compose profiles help).
- **Load tests on a laptop** measure relative change, not absolute capacity. Compare before and after on the same machine.

## Using Copilot here

- `.github/copilot-instructions.md` gives Copilot the project rules (layout, testing, conventions).
- Good prompt pattern: open the issue, paste its "What changes" and "How to check it" sections, and ask Copilot for the test first, then the code.
- Ask Copilot to explain each diff in terms of the issue's "Concepts" section. Understanding it is the point, not the code.
- Review generated SQL and Kafka configuration by hand. Those are what the interview will probe.

## Files

- `README.md`: overview and quick start
- `docs/IMPLEMENTATION_PLAN.md`: full plan and diagram interpretation
- `docs/reference-architecture.png`: the diagram
- `.github/copilot-instructions.md`: rules for Copilot
