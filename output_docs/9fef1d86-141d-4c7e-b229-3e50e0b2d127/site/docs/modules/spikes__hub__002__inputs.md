# Module — `spikes/HUB-002/inputs`

_Domain hint: `workflow/journey processing test fixtures`_

## Responsibility

Provides sample JSON fixture files used as test inputs for a journey/workflow processing spike (HUB-002). Contains an `example_journey_correct.json` defining a successful five-step data pipeline (initialize, load, transform, validate, save) and `example_journey_with_error.json` defining a three-step journey with an intentionally failing step for error-handling validation. This module is isolated with no code dependencies and serves purely as static test data.

## Public surface

- `example_journey_correct.json`
- `example_journey_with_error.json`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-002/inputs/example_journey_correct.json` | Provides a sample JSON configuration file that defines a complete data processing journey with fi… | — |
| `spikes/HUB-002/inputs/example_journey_with_error.json` | This file defines a test journey manifest containing three steps, with the second step intentiona… | — |

---

See also: [Modules index](index.md) — every module in this run.
