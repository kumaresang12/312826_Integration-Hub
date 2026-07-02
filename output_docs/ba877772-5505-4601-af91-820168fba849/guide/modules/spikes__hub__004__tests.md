# Module — `spikes/HUB-004/tests`

_Domain hint: `Event-driven logistics/manifest tracking (Kafka integration testing for a control-tower spike)`_

## Responsibility

Provides an integration test suite (isolated from other modules per the graph) that validates the HUB-004 spike's Kafka pipeline end-to-end, exercising `kafka_producer`, `control_tower_consumer`, and their configuration to verify event emission, consumption, field deserialization, correlation ID preservation, and latency requirements for manifest journey and step events.

## Collaborators

- `kafka.producer.kafka_producer`
- `kafka.consumer.control_tower_consumer`
- `kafka.config`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-004/tests/test_kafka_integration.py` | Integration test suite for Kafka producer and consumer functionality, verifying event emission, c… | — |

---

See also: [Modules index](index.md) — every module in this run.
