# Kafka Topic Design

## Overview

Control Tower and event emission use a **single manifest topic** for journey and step events from compiled manifests. The previous `skyhigh.journey.events.v1` and `skyhigh.step.events.v1` (plan-based) are **deprecated** and no longer produced or consumed.

## Topic Naming

Pattern: `{domain}.{event-type}.{version}`

## Topic

### `skyhigh.manifest.events.v1`

**Purpose**: Manifest journey and step events (from JourneyWorkflow / compiled manifests only).

**Partitioning**: By `tenant_id` (key: `{tenant_id}-{journey_id}` for journey.*, `{tenant_id}-{journey_id}-{step_id}` for step.*).

**Schema**: `schemas/manifest_event.avsc`. Evolve with **optional** fields only (BACKWARD).

**Event types**:
- `journey.started`, `journey.completed`, `journey.failed`
- `step.started`, `step.completed`, `step.failed`

**Payload**: Includes `journey_type` (linear, branching, looping, hitl) and shared optional fields for journey/step (plan_name, step_count, step_id, action, duration_ms, result, error_message, etc.).

**Retention**: 7 days  
**Replication**: 1 (dev)

## Correlation IDs

- `tenant_id`, `journey_id`, `workflow_run_id`, `trace_id`

## Schema Registry

- Subject: `skyhigh.manifest.events.v1-value`
- Compatibility: BACKWARD

## Consumer

- **Control Tower**: subscribes only to `skyhigh.manifest.events.v1`; consumer group `control-tower-consumer`.

## Deprecated

- `skyhigh.journey.events.v1`, `skyhigh.step.events.v1` (plan workflow): no longer used.
