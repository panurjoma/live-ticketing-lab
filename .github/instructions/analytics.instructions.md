---
applyTo: "analytics/**"
---
# Analytics standards
- Lake in MinIO (S3 API), Parquet, partitioned by `dt=YYYY-MM-DD` (event date, UTC).
- Spark jobs: PySpark with explicit schemas (no inference); transform functions are pure and separate from I/O so they are unit-testable with a local session; idempotent overwrite of one partition.
- Airflow: DAGs only orchestrate (call job entry points); backfill-safe, retries with backoff, data-interval based (`{{ ds }}`).
- Reports: deterministic for a given date; validate row counts and nulls before publishing.
