# Module — `spikes/HUB-006/gateway` (LLD)

The `spikes/HUB-006/gateway` module orchestrates the complete request lifecycle for connector invocations, enforcing residency and authorization policies, integrating authentication shims, and ensuring audit trails. It exposes a single entry point—`ConnectorGateway`—designed to compose the four collaborators (`audit`, `policy`, `shim`, `connectors`) into a governed execution flow. With zero fan-in and zero fan-out, this module sits isolated in the dependency graph, suggesting it serves as the composition root for the HUB-006 spike rather than a reusable layer. The lack of dependents implies that invocation begins here, while the absence of dependencies at the module level reflects that `audit`, `policy`, `shim`, and `connectors` exist as sibling modules rather than nested layers.

The public surface is deliberately narrow: `ConnectorGateway` alone, which encapsulates policy evaluation, authentication delegation, connector dispatch, response filtering, and logging without exposing the internal coordination logic. This tight surface constrains callers to a single governed pathway, reducing the risk of policy bypass or audit gaps. The collaborator list reveals a hub-and-spoke topology where `ConnectorGateway` fans out to all four governance concerns, positioning it as the central orchestrator rather than a thin pass-through.

For the two files that implement this responsibility and additional context on how `connector_gateway.py` structures the lifecycle, consult the Codebase Guide entry for `spikes/HUB-006/gateway`.

_Domain hint: `API gateway / connector governance and policy enforcement`_

## Responsibility

Provides a governed entry point for connector invocations, orchestrating the request lifecycle including residency and authorization policy checks, authentication shim integration, connector execution, response filtering, and audit logging. This module is isolated in the dependency graph and serves as the top-level gateway composition point within the HUB-006 spike.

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
| `spikes/HUB-006/gateway/__init__.py` | This is an initialization file for the gateway package that exposes the connector gateway functio… | — |
| `spikes/HUB-006/gateway/connector_gateway.py` | This file implements a ConnectorGateway that acts as a governed entry point for connector invocat… | `ConnectorGateway` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__006__gateway.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
