# Module — `spikes/HUB-004/tests`

_Domain hint: `Event-driven messaging / Kafka integration testing for a control-tower / manifest tracking system`_

## Responsibility

Provides integration tests for the HUB-004 spike's Kafka messaging layer, validating end-to-end production and consumption of manifest events (journey and step events) via `KafkaProducer` and `ControlTowerConsumer`. Tests verify correlation ID preservation and latency thresholds. This is an isolated test module with no fan-in or fan-out in the module graph, exercising the spike's Kafka producer, consumer, and config components directly.

## Collaborators

- `kafka.producer.kafka_producer`
- `kafka.consumer.control_tower_consumer`
- `kafka.config`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-004/tests/test_kafka_integration.py` | This file contains integration tests for Kafka producer and consumer functionality, verifying tha… | — |

---

See also: [Modules index](index.md) — every module in this run.
