# Module — `spikes/HUB-006/gateway` (LLD)

The `spikes/HUB-006/gateway` module serves as an API gateway and governance layer that coordinates external connector invocations with residency verification, OPA policy enforcement, authentication shim preparation, audit trail emission, and response filtering. It exposes a minimal public surface—`connector_gateway` and `ConnectorGateway`—re-exported through the package `__init__`, signaling a deliberate encapsulation of the coordination logic. The module collaborates with four sibling packages (`audit`, `policy`, `shim`, `connectors`) to assemble the governance pipeline, though the graph data shows zero fan-in and zero fan-out, confirming this is a standalone spike prototype not yet integrated into any consuming or consumed modules.

Because fan-in remains zero, no production code currently depends on `ConnectorGateway`, making this an exploratory composition root that validates the governance pattern before promotion to the main codebase. The lack of fan-out dependency tracking suggests the collaborators are either referenced via dynamic dispatch or reside outside the current module graph snapshot. Two files implement the package—`__init__.py` lifts the gateway symbol to package scope, while `connector_gateway.py` houses the coordination orchestration—with neither file flagged as degraded.

For the file-level breakdown, class responsibilities, and line-range details within this module, refer to the **Codebase Guide** entry for `spikes/HUB-006/gateway`.

_Domain hint: `API gateway / governance layer for external connector integrations (residency, policy, audit compliance)`_

## Responsibility

Implements the connector gateway package for the HUB-006 spike, exposing a `ConnectorGateway` that coordinates connector invocations with governance controls — residency verification, OPA policy enforcement, authentication shim preparation, audit trail emission, and response filtering. The package `__init__` re-exports the gateway module as the public entry point. Per the graph block, this module is currently isolated (no tracked fan-in or fan-out), suggesting it is a standalone spike prototype not yet wired into the broader system.

## At a glance

| Dimension | Value |
|---|---|
| Files | 2 |
| Public surface | 2 symbol(s) |
| Collaborators | 4 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `connector_gateway`
- `ConnectorGateway`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-006/gateway/__init__.py` | This is the main entry point for the gateway package. It serves as the package initialization fil… | `connector_gateway` |
| `spikes/HUB-006/gateway/connector_gateway.py` | This file implements a gateway that coordinates connector invocations with comprehensive governan… | `ConnectorGateway` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__006__gateway.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
