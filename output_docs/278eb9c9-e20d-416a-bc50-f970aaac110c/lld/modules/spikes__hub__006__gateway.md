# Module — `spikes/HUB-006/gateway` (LLD)

The `spikes/HUB-006/gateway` module implements a governance layer that intercepts and validates all invocations of external connectors, enforcing policy through OPA, routing authentication tokens via a shim, and writing structured audit events. With a fan-in and fan-out of zero, this module stands apart from the main dependency graph—no tracked internal callers and no graph-tracked dependencies—which signals it is a self-contained spike artifact rather than a production integration point. The single exported symbol `ConnectorGateway` serves as the intended entry point, wrapping calls to collaborators `audit`, `policy`, `shim`, and `connectors` to enforce a three-stage pipeline: policy evaluation, token exchange, and invocation logging.

The zero fan-in raises the question of whether this gateway is currently exercised by any runtime path or remains a prototype waiting for composition. If `ConnectorGateway` is meant to mediate all external connector traffic, the absence of graph-tracked dependents suggests either the spike has not yet been integrated into the hub's composition root, or its callers live outside the analyzed boundary. The collaborator list—`audit`, `policy`, `shim`, `connectors`—implies a horizontal composition pattern where the gateway orchestrates side effects across four peer modules, each responsible for a distinct concern in the governance pipeline.

For a file-level view of the two Python modules that implement this gateway, consult the Codebase Guide entry for `spikes/HUB-006/gateway`.

_Domain hint: `Connector governance / API gateway for policy-enforced external integrations`_

## Responsibility

Provides a governance layer between the hub and external connectors, enforcing security policies (via OPA), managing token exchange through an auth shim, and maintaining an audit trail for all connector invocations. This module is currently isolated (no graph-tracked internal callers or dependencies), suggesting it is a self-contained spike prototype exposing `ConnectorGateway` as its primary entry point.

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
| `spikes/HUB-006/gateway/__init__.py` | This is a package initialization file for the gateway module. It imports from the connector_gatew… | — |
| `spikes/HUB-006/gateway/connector_gateway.py` | This file implements the ConnectorGateway, a governance layer that sits between the hub and exter… | `ConnectorGateway` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__006__gateway.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
