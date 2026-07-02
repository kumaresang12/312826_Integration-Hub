# Module — `spikes/HUB-002/inputs` (LLD)

The `spikes/HUB-002/inputs` module is a leaf data-only fixture directory with zero fan-in and zero fan-out, supplying JSON journey configurations for the HUB-002 spike's workflow execution tests. Its public surface comprises two static files—`example_journey_correct.json` and `example_journey_with_error.json`—which define sequential step chains (initialize, load, transform, validate, save) that drive the spike's journey runner. The absence of code symbols and collaborators reflects the module's role as a pure input boundary: it is consumed as data by whichever harness orchestrates the spike, but exports no functions or classes itself.

Because the module sits in complete isolation from the dependency graph, engineers onboarding to HUB-002 can treat it as a known-good fixture set without chasing upstream dependencies. The `example_journey_with_error.json` deliberately injects a failure at step 2, exercising error-handling paths and demonstrating the spike's resilience contract. This separation of test data from test logic keeps the spike's orchestration concerns decoupled from its input shape.

For the full file listing and per-file purpose summaries, see the Codebase Guide entry for `spikes/HUB-002/inputs`.

_Domain hint: `Journey/workflow execution test fixtures for the HUB-002 spike`_

## Responsibility

Provides static JSON test fixtures for the HUB-002 spike, defining example journey configurations used as inputs for journey processing workflows. Includes both a happy-path journey (`example_journey_correct.json`) with sequential initialize/load/transform/validate/save steps, and an error-scenario journey (`example_journey_with_error.json`) that triggers a failure at step 2 to exercise error-handling paths. This module is isolated in the dependency graph — it exposes no code symbols and is consumed as data files by whichever harness or runner drives the spike.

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
| `spikes/HUB-002/inputs/example_journey_correct.json` | Provides a sample JSON configuration for a data processing journey with five sequential steps: in… | — |
| `spikes/HUB-002/inputs/example_journey_with_error.json` | Provides a test journey configuration with intentionally failing step (step 2) to validate error… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__002__inputs.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
