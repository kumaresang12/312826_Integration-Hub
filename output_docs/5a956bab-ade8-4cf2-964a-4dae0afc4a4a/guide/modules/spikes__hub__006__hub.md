# Module — `spikes/HUB-006/hub`

_Domain hint: `Integration/workflow orchestration hub`_

## Responsibility

Provides the central `hub` package that coordinates integration workflow execution. The `IntegrationHub` class in `integration_hub.py` orchestrates workflow runs by dispatching connector steps through a gateway and recording every interaction via an audit trail. The package `__init__.py` re-exports functionality from `integration_hub` to expose it at the package level. This module is isolated in the dependency graph (no fan-in or fan-out to other tracked modules), suggesting it is a self-contained spike prototype.

## Public surface

- `IntegrationHub`

## Collaborators

- `audit`
- `gateway`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-006/hub/__init__.py` | This file serves as the package initializer for the 'hub' module, importing functionality from th… | — |
| `spikes/HUB-006/hub/integration_hub.py` | This file implements the IntegrationHub class, which orchestrates workflow execution by managing… | `IntegrationHub` |

---

See also: [Modules index](index.md) — every module in this run.
