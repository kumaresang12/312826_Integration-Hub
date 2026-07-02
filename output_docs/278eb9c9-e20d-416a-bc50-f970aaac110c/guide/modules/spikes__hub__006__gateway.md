# Module — `spikes/HUB-006/gateway`

_Domain hint: `Connector governance / API gateway for policy-enforced external integrations`_

## Responsibility

Provides a governance layer between the hub and external connectors, enforcing security policies (via OPA), managing token exchange through an auth shim, and maintaining an audit trail for all connector invocations. This module is currently isolated (no graph-tracked internal callers or dependencies), suggesting it is a self-contained spike prototype exposing `ConnectorGateway` as its primary entry point.

## Public surface

- `ConnectorGateway`

## Collaborators

- `audit`
- `policy`
- `shim`
- `connectors`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-006/gateway/__init__.py` | This is a package initialization file for the gateway module. It imports from the connector_gatew… | — |
| `spikes/HUB-006/gateway/connector_gateway.py` | This file implements the ConnectorGateway, a governance layer that sits between the hub and exter… | `ConnectorGateway` |

---

See also: [Modules index](index.md) — every module in this run.
