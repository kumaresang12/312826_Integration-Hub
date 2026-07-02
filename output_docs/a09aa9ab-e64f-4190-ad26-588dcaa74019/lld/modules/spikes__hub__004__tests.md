# Module — `spikes/HUB-004/tests` (LLD)

The `spikes/HUB-004/tests` directory exercises the Kafka integration layer for the HUB-004 spike, validating end-to-end production and consumption of manifest events through direct collaborations with `kafka.producer.kafka_producer`, `kafka.consumer.control_tower_consumer`, and `kafka.config`. This module maintains zero fan-in and zero fan-out, reflecting its role as a test harness isolated from the broader module graph—no other module depends on it, and it itself depends on no modules, only on individual collaborators. The absence of a public surface reinforces this isolation: the single file here exists purely to exercise the spike's Kafka components, not to export symbols for reuse.

The tests validate correlation ID preservation across producer-consumer round-trips and enforce latency thresholds for journey and step events, ensuring that the spike's messaging contract holds under integration conditions. Because this module has no dependents and no dependencies in the module graph, it cannot be misused as a shared utility or inadvertently coupled into the system's runtime behaviour. For engineers onboarding to the spike, this test module offers a concrete demonstration of how the producer and consumer are intended to collaborate, though its zero-connectivity status means it won't help you trace architectural flows beyond the spike boundary.

Consult the Codebase Guide entry for `spikes/HUB-004/tests` to review the single test file inside and understand the specific scenarios it covers.

_Domain hint: `Event-driven messaging / Kafka integration testing for a control-tower / manifest tracking system`_

## Responsibility

Provides integration tests for the HUB-004 spike's Kafka messaging layer, validating end-to-end production and consumption of manifest events (journey and step events) via `KafkaProducer` and `ControlTowerConsumer`. Tests verify correlation ID preservation and latency thresholds. This is an isolated test module with no fan-in or fan-out in the module graph, exercising the spike's Kafka producer, consumer, and config components directly.

## At a glance

| Dimension | Value |
|---|---|
| Files | 1 |
| Public surface | 0 symbol(s) |
| Collaborators | 3 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-004/tests/test_kafka_integration.py` | This file contains integration tests for Kafka producer and consumer functionality, verifying tha… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__004__tests.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
