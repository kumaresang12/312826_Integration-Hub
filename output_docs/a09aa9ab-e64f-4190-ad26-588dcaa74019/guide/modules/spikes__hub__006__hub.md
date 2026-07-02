# Module — `spikes/HUB-006/hub`

_Domain hint: `Integration/workflow orchestration platform`_

## Responsibility

Provides the `hub` package which centralizes workflow orchestration via the `IntegrationHub` class. It coordinates workflow runs by dispatching connector calls through a gateway and recording interactions through an audit layer, acting as the top-level entry point for multi-connector workflow integration in the HUB-006 spike.

## Public surface

- `IntegrationHub`

## Collaborators

- `audit`
- `gateway`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-006/hub/__init__.py` | This file serves as the package initializer for the 'hub' module. It imports functionality from t… | — |
| `spikes/HUB-006/hub/integration_hub.py` | This file defines the IntegrationHub class, which orchestrates workflow execution by managing wor… | `IntegrationHub` |

---

See also: [Modules index](index.md) — every module in this run.
