# Module — `spikes/HUB-002/inputs`

_Domain hint: `Journey/workflow execution test fixtures for the HUB-002 spike`_

## Responsibility

Provides static JSON test fixtures for the HUB-002 spike, defining example journey configurations used as inputs for journey processing workflows. Includes both a happy-path journey (`example_journey_correct.json`) with sequential initialize/load/transform/validate/save steps, and an error-scenario journey (`example_journey_with_error.json`) that triggers a failure at step 2 to exercise error-handling paths. This module is isolated in the dependency graph — it exposes no code symbols and is consumed as data files by whichever harness or runner drives the spike.

## Public surface

- `example_journey_correct.json`
- `example_journey_with_error.json`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-002/inputs/example_journey_correct.json` | Provides a sample JSON configuration for a data processing journey with five sequential steps: in… | — |
| `spikes/HUB-002/inputs/example_journey_with_error.json` | Provides a test journey configuration with intentionally failing step (step 2) to validate error… | — |

---

See also: [Modules index](index.md) — every module in this run.
