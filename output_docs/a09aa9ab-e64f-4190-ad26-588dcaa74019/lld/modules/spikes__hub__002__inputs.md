# Module — `spikes/HUB-002/inputs` (LLD)

The `spikes/HUB-002/inputs` module is a leaf fixture directory housing two static JSON journey definitions that serve as test inputs for the HUB-002 spike's pipeline execution system. With zero fan-in and zero fan-out, it carries no code dependencies and exports no programmatic symbols—its public surface consists solely of the data files `example_journey_correct.json` and `example_journey_with_error.json`. One fixture represents a valid multi-step pipeline configuration, while the other contains an intentional failure in the middle step, allowing the spike to exercise both success and error-handling paths in the journey execution logic.

Because this module is purely data, its collaborators list is empty and it sits at the edge of the dependency graph. Consumers of these fixtures—likely the spike's main orchestration or test harness—read the JSON directly rather than importing code symbols. This isolation makes the module trivial to reason about but also means that discovering which code *uses* these fixtures requires searching for file-path references rather than following import edges.

For the full file listing and per-file annotations, see the Codebase Guide entry for `spikes/HUB-002/inputs`.

_Domain hint: `Journey/pipeline execution test fixtures`_

## Responsibility

Provides static JSON fixture files representing example journey definitions used as inputs for the HUB-002 spike. Contains both a valid multi-step pipeline configuration (`example_journey_correct.json`) and an intentionally failing configuration (`example_journey_with_error.json`) to exercise happy-path and error-handling scenarios in the journey execution system. This module is isolated with no code dependencies — it purely supplies sample data.

## At a glance

| Dimension | Value |
|---|---|
| Files | 2 |
| Public surface | 2 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `example_journey_correct.json`
- `example_journey_with_error.json`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-002/inputs/example_journey_correct.json` | Provides a complete example journey definition in JSON format for a data processing pipeline. Thi… | — |
| `spikes/HUB-002/inputs/example_journey_with_error.json` | Defines a test journey configuration with three steps (start, middle, end) where the middle step… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__002__inputs.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
