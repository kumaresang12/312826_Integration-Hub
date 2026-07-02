# Module — `spikes/HUB-004/tests`

_Domain hint: `Event-driven messaging / manifest tracking (Kafka integration spike)`_

## Responsibility

Provides integration tests for the HUB-004 Kafka messaging spike, validating end-to-end production and consumption of manifest journey and step events through Kafka. Tests verify correlation ID propagation, payload field correctness, and latency thresholds against the local Kafka producer/consumer components and configuration. This module is isolated in the dependency graph and serves as a standalone test suite for the spike.

## Collaborators

- `kafka.producer.kafka_producer`
- `kafka.consumer.control_tower_consumer`
- `kafka.config`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-004/tests/test_kafka_integration.py` | Integration test file for Kafka producer and consumer functionality, verifying that manifest even… | — |

---

See also: [Modules index](index.md) — every module in this run.
