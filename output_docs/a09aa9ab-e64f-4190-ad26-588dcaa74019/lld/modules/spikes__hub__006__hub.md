# Module — `spikes/HUB-006/hub` (LLD)

The `spikes/HUB-006/hub` module serves as the composition root for the HUB-006 spike's multi-connector workflow orchestration, exporting a single public surface: the `IntegrationHub` class. This class coordinates workflow runs by delegating connector invocations to a `gateway` collaborator and recording interactions through an `audit` collaborator, positioning itself as the top-level entry point for integration scenarios. With zero fan-in and zero fan-out at the module boundary, `hub` acts as an isolated orchestrator within the spike, neither depending on other modules nor being depended upon by them—its collaborators are cross-cutting concerns rather than layered dependencies.

The public surface is intentionally narrow: `IntegrationHub` concentrates the coordination logic, while the two collaborators (`gateway` and `audit`) handle side-effect surfaces for external connector dispatch and interaction logging. This design keeps the hub's responsibilities focused on workflow sequencing without coupling it to connector implementation details or persistence mechanisms. The module contains only two files, with `integration_hub.py` housing the core orchestration logic and `__init__.py` re-exporting the public class.

For a complete file listing and per-file purpose descriptions, consult the **Codebase Guide** entry for `spikes/HUB-006/hub`, which enumerates both files and their roles within this composition root.

_Domain hint: `Integration/workflow orchestration platform`_

## Responsibility

Provides the `hub` package which centralizes workflow orchestration via the `IntegrationHub` class. It coordinates workflow runs by dispatching connector calls through a gateway and recording interactions through an audit layer, acting as the top-level entry point for multi-connector workflow integration in the HUB-006 spike.

## At a glance

| Dimension | Value |
|---|---|
| Files | 2 |
| Public surface | 1 symbol(s) |
| Collaborators | 2 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `IntegrationHub`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-006/hub/__init__.py` | This file serves as the package initializer for the 'hub' module. It imports functionality from t… | — |
| `spikes/HUB-006/hub/integration_hub.py` | This file defines the IntegrationHub class, which orchestrates workflow execution by managing wor… | `IntegrationHub` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__006__hub.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
