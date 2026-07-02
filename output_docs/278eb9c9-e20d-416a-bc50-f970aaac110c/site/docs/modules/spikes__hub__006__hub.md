# Module — `spikes/HUB-006/hub`

_Domain hint: `Workflow orchestration / integration platform`_

## Responsibility

Implements the integration hub package, which orchestrates workflow execution by managing workflow runs, dispatching connector steps through a Gateway, and coordinating audit logging of connector invocations. The package exposes `IntegrationHub` as its primary entry point via the `integration_hub` submodule. This module appears to be isolated in the current dependency graph, suggesting it is a standalone spike or top-level orchestrator not yet consumed by other modules in the analyzed scope.

## Public surface

- `IntegrationHub`

## Collaborators

- `audit`
- `gateway`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-006/hub/__init__.py` | This is the package initialization file for the hub module. It imports from the integration_hub s… | — |
| `spikes/HUB-006/hub/integration_hub.py` | This file implements the IntegrationHub class, which orchestrates workflow execution by managing… | `IntegrationHub` |

---

See also: [Modules index](index.md) — every module in this run.
