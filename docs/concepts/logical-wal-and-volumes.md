# Logical WAL and volumes (issue #4)

## Why Debezium needs `wal_level=logical`
PostgreSQL's write-ahead log (WAL) normally records physical page changes, which is enough for crash recovery and replicas. Change data capture needs row-level changes (which row, old and new values). `wal_level=logical` adds that information so a logical decoding plugin (`pgoutput`) can stream committed row changes through a replication slot. Debezium reads that stream. Without it, the outbox rows cannot be streamed to Kafka.

A replication slot makes PostgreSQL keep WAL until the consumer confirms it. A stopped connector therefore lets WAL pile up and fill the disk (drill #43).

## What a volume protects, and what it does not
- Protects: data surviving `docker compose down` and container recreation (`postgres-data`, `cockroach-data`).
- Does not protect: `docker compose down -v` or deleting the volume; disk failure on the host; logical mistakes (a bad `DELETE` is durably stored); a single node is not replicated. Real durability needs backups, replicas and for CockroachDB a replication factor above one (three nodes in #35).
