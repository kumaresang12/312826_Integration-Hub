# Module — `spikes/HUB-006/gateway`

_Domain hint: `API gateway / governance layer for external connector integrations (residency, policy, audit compliance)`_

## Responsibility

Implements the connector gateway package for the HUB-006 spike, exposing a `ConnectorGateway` that coordinates connector invocations with governance controls — residency verification, OPA policy enforcement, authentication shim preparation, audit trail emission, and response filtering. The package `__init__` re-exports the gateway module as the public entry point. Per the graph block, this module is currently isolated (no tracked fan-in or fan-out), suggesting it is a standalone spike prototype not yet wired into the broader system.

## Public surface

- `connector_gateway`
- `ConnectorGateway`

## Collaborators

- `audit`
- `policy`
- `shim`
- `connectors`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-006/gateway/__init__.py` | This is the main entry point for the gateway package. It serves as the package initialization fil… | `connector_gateway` |
| `spikes/HUB-006/gateway/connector_gateway.py` | This file implements a gateway that coordinates connector invocations with comprehensive governan… | `ConnectorGateway` |

---

See also: [Modules index](index.md) — every module in this run.
