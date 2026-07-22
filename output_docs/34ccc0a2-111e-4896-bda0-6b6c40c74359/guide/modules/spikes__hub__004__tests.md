# Module — `spikes/HUB-004/tests`

_Domain hint: `Event-driven messaging / Control Tower manifest event pipeline`_

## Responsibility

Provides integration tests for the HUB-004 Kafka spike, verifying that the manifest event producer and Control Tower consumer correctly publish, consume, preserve correlation IDs, and meet latency SLAs. This module is isolated in the dependency graph and exists purely as a test harness for the spike's Kafka components.

## Collaborators

- `kafka.producer.kafka_producer`
- `kafka.consumer.control_tower_consumer`
- `kafka.config`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-004/tests/test_kafka_integration.py` | Integration test suite for Kafka producer and consumer functionality, verifying event production,… | — |

---

See also: [Modules index](index.md) — every module in this run.
