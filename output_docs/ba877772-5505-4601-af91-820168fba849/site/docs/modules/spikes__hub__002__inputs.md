# Module — `spikes/HUB-002/inputs`

_Domain hint: `workflow/journey orchestration test fixtures`_

## Responsibility

Provides example JSON journey manifest inputs for the HUB-002 spike, including a happy-path multi-step data processing journey (`example_journey_correct.json`) and an error-scenario journey (`example_journey_with_error.json`) with a step configured to fail. These fixtures serve as test/demonstration inputs for journey execution and error-handling behavior. This module is isolated with no code dependencies.

## Public surface

- `example_journey_correct.json`
- `example_journey_with_error.json`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-002/inputs/example_journey_correct.json` | Provides a complete example JSON configuration defining a data processing journey with five seque… | — |
| `spikes/HUB-002/inputs/example_journey_with_error.json` | This JSON file defines a test journey manifest containing three steps (greet, fail, farewell) whe… | — |

---

See also: [Modules index](index.md) — every module in this run.
