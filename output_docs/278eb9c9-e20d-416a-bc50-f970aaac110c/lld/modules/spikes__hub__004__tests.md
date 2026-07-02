# Module — `spikes/HUB-004/tests` (LLD)

The `spikes/HUB-004/tests` module sits outside the mainline dependency graph with zero fan-in and zero fan-out, acting as a standalone test suite for the Kafka messaging spike. It validates end-to-end production and consumption of manifest journey and step events by reaching directly into three collaborators: `kafka.producer.kafka_producer`, `kafka.consumer.control_tower_consumer`, and `kafka.config`. This direct coupling to implementation modules rather than stable interfaces reflects the experimental nature of a spike—integration tests here probe low-level producer and consumer behaviour, verifying correlation ID propagation, payload field correctness, and latency thresholds against a local Kafka instance.

The module exports no public surface, consistent with its role as a test fixture that other modules never import. The single file `test_kafka_integration.py` contains the integration test logic, exercising the spike's components in isolation from the broader system. Because no dependent modules exist, changes to these tests carry no ripple risk beyond the spike itself, though the tight coupling to producer and consumer internals means test maintenance will track any refactoring of those collaborators.

For the file-level breakdown and implementation details within this test module, consult the **Codebase Guide** entry for `spikes/HUB-004/tests`.

_Domain hint: `Event-driven messaging / manifest tracking (Kafka integration spike)`_

## Responsibility

Provides integration tests for the HUB-004 Kafka messaging spike, validating end-to-end production and consumption of manifest journey and step events through Kafka. Tests verify correlation ID propagation, payload field correctness, and latency thresholds against the local Kafka producer/consumer components and configuration. This module is isolated in the dependency graph and serves as a standalone test suite for the spike.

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
| `spikes/HUB-004/tests/test_kafka_integration.py` | Integration test file for Kafka producer and consumer functionality, verifying that manifest even… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__004__tests.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
