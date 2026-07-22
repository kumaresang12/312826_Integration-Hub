# Module — `spikes/HUB-006/hub`

_Domain hint: `Workflow integration and orchestration`_

## Responsibility

Provides the `IntegrationHub` orchestration layer that manages workflow runs, executes connector steps via a gateway, and coordinates with audit services to record operations. The package's `__init__.py` re-exports the integration_hub submodule to expose the API at the package level. Currently isolated in the dependency graph (no fan-in or fan-out modules tracked), suggesting a standalone spike implementation.

## Public surface

- `IntegrationHub`

## Collaborators

- `audit`
- `gateway`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-006/hub/__init__.py` | This file serves as the package initializer for the 'hub' module. It imports functionality from t… | — |
| `spikes/HUB-006/hub/integration_hub.py` | This file implements the IntegrationHub class, which orchestrates workflow execution by managing… | `IntegrationHub` |

---

See also: [Modules index](index.md) — every module in this run.
