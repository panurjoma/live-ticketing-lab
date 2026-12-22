# Kafka, KRaft and Kafka Connect (issue #5)

## Vocabulary
- **Topic**: a named, append-only log. **Partition**: a topic is split into several logs; messages with the same key go to the same partition, so their order is kept.
- **Offset**: the position of a message inside a partition. A consumer's progress is an offset.
- **Consumer group**: consumers sharing the work; each partition is read by one member of the group.
- **Broker**: a Kafka process that stores partitions and serves clients.

## KRaft
Kafka keeps cluster metadata (topics, partition leaders, configs) in an internal replicated log managed by controller nodes with the Raft protocol. This removes ZooKeeper: one system to run, faster failover, higher partition limits. Here one node has both roles (`broker,controller`).

## Kafka Connect and Debezium
Connect is a runtime that runs connectors and stores their configuration, offsets and status in Kafka topics (`connect_configs`, `connect_offsets`, `connect_statuses`). Debezium's PostgreSQL connector runs inside it: it reads the logical WAL through a replication slot and publishes row changes to Kafka. Connectors are registered through the REST API on port 8083 (done for the outbox in M1).

## Local settings
- Topic auto-creation is off, so topics are created on purpose (partition count matters: it can be increased later, never decreased, and increasing it changes the key-to-partition mapping).
- Replication factor is 1 and `min.insync.replicas` is 1 on purpose: there is one broker, so this is not durable against a node loss. A real cluster uses RF 3 with `min.insync.replicas=2` and producers on `acks=all`.
- Data lives in the `kafka-data` volume through `KAFKA_LOG_DIRS=/var/lib/kafka/data`. The image's default `log.dirs` is `/tmp`, so mounting a volume alone would store nothing.
- Two listeners: `kafka:9092` for containers and `localhost:29092` for the host.
