---
applyTo: "infra/compose.yaml,infra/**/Dockerfile,observability/**,load/**,.github/workflows/**,Makefile"
---
# Platform standards
- Docker Compose v2 with profiles per concern; pinned image tags; healthchecks with `depends_on: condition: service_healthy`; defaults in `compose.yaml` match service env defaults.
- Observability as code: OTel collector config, Prometheus rules and Grafana dashboards (JSON) are committed. Traces go to Tempo, logs to Loki, metrics to Prometheus, correlated by `trace_id`.
- Alert on symptoms: p99 latency, error rate, consumer lag per partition, replication slot size.
- Locust: profiles for normal, spike and abusive buyers; fixed seeds; compare before and after on the same machine.
- CI (GitHub Actions): `uv sync`, ruff, mypy, unit tests, then integration tests with Compose. `Makefile` targets are the single entry point (`up`, `test`, `lint`, `connectors`, `load-spike`, `down`).
