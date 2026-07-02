# Module — `spikes/HUB-006/hub`

_Domain hint: `Workflow orchestration / integration platform (HUB spike)`_

## Responsibility

This module provides the core integration hub orchestration layer, exposing the `IntegrationHub` class which manages workflow runs by generating unique run identifiers, tracking execution state, coordinating connector step execution through a gateway, and emitting audit events during workflow lifecycle. The package's `__init__.py` re-exports the hub API from `integration_hub`. The module appears to be isolated in the dependency graph (likely a spike/prototype), though its implementation references `audit` and `gateway` collaborators for cross-cutting concerns.

## Public surface

- `IntegrationHub`

## Collaborators

- `audit`
- `gateway`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-006/hub/__init__.py` | This file serves as the package initializer for the 'hub' module. It imports from the integration… | — |
| `spikes/HUB-006/hub/integration_hub.py` | This file implements the IntegrationHub class which orchestrates workflow execution by managing w… | `IntegrationHub` |

---

See also: [Modules index](index.md) — every module in this run.
