# Module — `spikes/HUB-004/tests`

_Domain hint: `Event streaming / observability integration testing for a manifest-driven journey orchestration system`_

## Responsibility

Provides integration tests for the HUB-004 spike's Kafka event pipeline, validating end-to-end producer/consumer behavior including manifest event emission for journey and step types, correlation ID preservation across messages, and message latency characteristics. This test module is isolated in the dependency graph and exercises the `kafka` submodules (`kafka_producer`, `control_tower_consumer`, `config`) directly via pytest.

## Collaborators

- `kafka.producer.kafka_producer`
- `kafka.consumer.control_tower_consumer`
- `kafka.config`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-004/tests/test_kafka_integration.py` | Integration test file for Kafka producer and consumer functionality. Tests end-to-end event emiss… | — |

---

See also: [Modules index](index.md) — every module in this run.
