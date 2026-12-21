# Agent system

Minimal set of Copilot agents (`.github/agents/`) with handoffs by the area of code being touched. Standards load by path from `.github/instructions/`.

```mermaid
flowchart TD
    Issue([GitHub issue]) --> Router

    Router{{"router<br/>reads the issue, picks the area"}}

    Router -->|"services/**"| Service["service-dev<br/>services.instructions.md"]
    Router -->|"postgres, cockroach, kafka,<br/>debezium, SQL, outbox"| Data["data-events<br/>data-events.instructions.md"]
    Router -->|"analytics/**"| Analytics["analytics<br/>analytics.instructions.md"]
    Router -->|"compose, observability,<br/>load, CI"| Platform["platform<br/>platform.instructions.md"]

    Service <-->|"schema / topic / outbox contract"| Data
    Service -->|"compose, metrics, load"| Platform
    Data -->|"lag and slot-size metrics"| Platform
    Platform -->|"instrumentation in code"| Service
    Analytics -->|"source event or sink change"| Data

    Service --> Reviewer
    Data --> Reviewer
    Analytics --> Reviewer
    Platform --> Reviewer

    Reviewer{{"reviewer (read-only)<br/>scope, tests, hexagonal boundaries,<br/>40001 retry, dual writes, idempotency, traceparent"}}
    Reviewer -->|"issue-scoped PR"| PR([Pull request: Closes #N])
    Reviewer -.->|"fix belongs to another area"| Router
```

## Rules

- One issue, one agent at a time. When work crosses a boundary, finish the current layer and hand off with the contract stated explicitly.
- Shared surfaces between layers are contracts only: SQL schema, Kafka topic and key, event schema, HTTP API, `traceparent` propagation. Change a contract only in the owning agent's area.
- Every diff ends with `reviewer`.
