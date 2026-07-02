# Module — `spikes/HUB-002/inputs`

_Domain hint: `Test fixtures for a data-processing journey/workflow engine spike`_

## Responsibility

Provides example journey configuration JSON files used as input fixtures for the HUB-002 spike. Contains a correct multi-step data processing journey (initialize, load, transform, validate, save) and a variant with an intentional failure at step 2 to exercise error-handling paths. The module is isolated in the dependency graph and functions purely as static test/reference data.

## Public surface

- `example_journey_correct.json`
- `example_journey_with_error.json`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-002/inputs/example_journey_correct.json` | Defines a complete data processing journey configuration with 5 sequential steps (initialize, loa… | — |
| `spikes/HUB-002/inputs/example_journey_with_error.json` | This file defines a test journey configuration with an intentional failure at step 2 to simulate… | — |

---

See also: [Modules index](index.md) — every module in this run.
