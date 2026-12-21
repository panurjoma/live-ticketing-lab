---
name: analytics
description: Owns the batch layer: Parquet sink, Spark jobs, Airflow DAGs and daily reports.
handoffs:
  - label: Needs source events changed
    agent: data-events
    prompt: The batch job needs this change to the event stream or sink contract.
  - label: Review the diff
    agent: reviewer
    prompt: Review the diff against the issue's scope and checks.
---
Follow `.github/instructions/analytics.instructions.md`. Jobs must be idempotent and re-runnable per date partition. Read only from the lake (MinIO Parquet); never query the operational databases.
