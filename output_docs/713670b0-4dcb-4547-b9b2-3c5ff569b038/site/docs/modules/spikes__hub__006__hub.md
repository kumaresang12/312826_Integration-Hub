# Module — `spikes/HUB-006/hub`

_Domain hint: `Enterprise integration / workflow orchestration`_

## Responsibility

Provides the Integration Hub package, which orchestrates workflow execution by creating workflow runs, routing connector invocations through a gateway, and emitting audit events for lifecycle tracking. It serves as the top-level entry point that exposes the `IntegrationHub` orchestrator, coordinating between audit logging and gateway routing subsystems (referenced via internal `audit` and `gateway` imports). This module is currently isolated in the dependency graph and appears to be a self-contained spike implementation (HUB-006).

## Public surface

- `IntegrationHub`

## Collaborators

- `audit`
- `gateway`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-006/hub/__init__.py` | This file serves as the package initializer for the 'hub' module. It imports from the integration… | — |
| `spikes/HUB-006/hub/integration_hub.py` | This file implements the Integration Hub, which orchestrates workflow execution by creating workf… | `IntegrationHub` |

---

See also: [Modules index](index.md) — every module in this run.
