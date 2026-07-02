# Module — `spikes/HUB-002/inputs`

_Domain hint: `Journey/pipeline execution test fixtures`_

## Responsibility

Provides static JSON fixture files representing example journey definitions used as inputs for the HUB-002 spike. Contains both a valid multi-step pipeline configuration (`example_journey_correct.json`) and an intentionally failing configuration (`example_journey_with_error.json`) to exercise happy-path and error-handling scenarios in the journey execution system. This module is isolated with no code dependencies — it purely supplies sample data.

## Public surface

- `example_journey_correct.json`
- `example_journey_with_error.json`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-002/inputs/example_journey_correct.json` | Provides a complete example journey definition in JSON format for a data processing pipeline. Thi… | — |
| `spikes/HUB-002/inputs/example_journey_with_error.json` | Defines a test journey configuration with three steps (start, middle, end) where the middle step… | — |

---

See also: [Modules index](index.md) — every module in this run.
