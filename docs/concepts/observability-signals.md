# Observability: three signals, one trace id

Issue #6.

**What runs.** Services send traces, metrics and logs over OTLP to the OpenTelemetry collector (`observability/otel-collector.yaml`). The collector routes each signal to its store: traces to Tempo, metrics to Prometheus (scraped from the collector on port 8889), logs to Loki (its native OTLP endpoint). Grafana on http://localhost:3000 has all three provisioned as data sources.

**The three signals.**
- **Metrics** answer "is something wrong?": cheap, aggregated numbers such as request rate, error rate and latency histograms (`http_server_duration_milliseconds_*`). Alerts are built on these.
- **Traces** answer "where is the time going?": one trace per request, made of spans across services. A slow purchase shows which hop was slow.
- **Logs** answer "what exactly happened?": detailed events. Each log written inside a span carries its `trace_id`, so Grafana jumps from a trace to its logs and back.

**Context propagation.** The W3C `traceparent` header (`00-<trace id>-<parent span id>-<flags>`) carries the trace from one service to the next. The FastAPI instrumentation reads it on every request and continues the same trace (see `test_incoming_traceparent_is_continued`). Later issues carry it through the outbox row and Kafka headers (#13), where no HTTP header exists.

**Design choice.** Telemetry setup lives in `booking/adapters/telemetry.py`, outside the domain. Export turns on only when `OTEL_EXPORTER_OTLP_ENDPOINT` is set, so unit tests need no collector.

**Check it.** `make up`, call `curl localhost:8000/health`, then in Grafana: Explore → Tempo → search service `booking`; Explore → Loki → `{service_name="booking"}`; Explore → Prometheus → `http_server_duration_milliseconds_count`.

**Interview angle: what would you alert on first for a ticketing system?** Symptoms the buyer feels, not causes: purchase error rate, p99 latency of reserve and confirm, and time from payment to ticket (end-to-end, which later means consumer lag and Debezium replication slot size). CPU or memory alone are for dashboards, not pages.
