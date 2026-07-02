# Module — `spikes/HUB-004/tests`

_Domain hint: `Control tower / event-driven manifest processing (logistics or supply-chain hub messaging)`_

## Responsibility

Provides integration tests for the HUB-004 spike's Kafka messaging layer, exercising the `kafka_producer` and `control_tower_consumer` components to verify end-to-end event production and consumption, correlation ID propagation, and latency requirements for manifest events. This module is isolated (no fan-in/fan-out in the graph) and functions as a standalone test suite for the spike.

## Collaborators

- `kafka.producer.kafka_producer`
- `kafka.consumer.control_tower_consumer`
- `kafka.config`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-004/tests/test_kafka_integration.py` | Integration tests for Kafka producer and consumer components, verifying event production, consump… | — |

---

See also: [Modules index](index.md) — every module in this run.
