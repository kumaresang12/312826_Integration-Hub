# Module — `spikes/HUB-006/gateway` (LLD)

The `spikes/HUB-006/gateway` module owns the governance boundary around all external connector invocations, enforcing policy-driven access control by composing four sibling modules: `audit`, `policy`, `shim`, and `connectors`. Its single public surface—the `ConnectorGateway` class—orchestrates OPA policy evaluation, authentication token exchange, response filtering, and audit logging in a fixed pipeline, ensuring that no connector call bypasses security checks. This composition root design centralizes side-effect coordination, making the gateway the natural point for integration testing or swap-out of policy engines.

The module exhibits zero fan-in and zero fan-out because it sits within a spike directory isolated from the broader codebase; production deployment would likely show high fan-in as application controllers route connector requests through `ConnectorGateway`. The four collaborator dependencies reflect horizontal coupling to specialist services rather than layered abstraction—each sibling handles one governance concern (policy decision, credential refresh, audit persistence, connector dispatch), and the gateway sequences their execution. No cyclic dependencies appear in the neighbourhood, suggesting clear responsibility boundaries among the spike's modules.

For the complete file listing and per-file purpose statements, see the **Codebase Guide** entry for `spikes/HUB-006/gateway`, which covers both `__init__.py` and `connector_gateway.py`.

_Domain hint: `API gateway / policy-enforced connector governance`_

## Responsibility

Provides a governance gateway layer that mediates connector invocations by orchestrating OPA policy checks, authentication token exchange, response filtering, and audit trail recording. The `ConnectorGateway` composes services from sibling modules (`audit`, `policy`, `shim`, `connectors`) to enforce policy-driven access control around external connector calls.

## At a glance

| Dimension | Value |
|---|---|
| Files | 2 |
| Public surface | 1 symbol(s) |
| Collaborators | 4 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `ConnectorGateway`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-006/gateway/__init__.py` | This file serves as the package initializer for the gateway module, making it importable as a Pyt… | — |
| `spikes/HUB-006/gateway/connector_gateway.py` | This file implements a ConnectorGateway that serves as a governance layer for connector invocatio… | `ConnectorGateway` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__006__gateway.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
