# Module — `spikes/HUB-006/gateway`

_Domain hint: `API gateway / policy-enforced connector governance`_

## Responsibility

Provides a governance gateway layer that mediates connector invocations by orchestrating OPA policy checks, authentication token exchange, response filtering, and audit trail recording. The `ConnectorGateway` composes services from sibling modules (`audit`, `policy`, `shim`, `connectors`) to enforce policy-driven access control around external connector calls.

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
| `spikes/HUB-006/gateway/__init__.py` | This file serves as the package initializer for the gateway module, making it importable as a Pyt… | — |
| `spikes/HUB-006/gateway/connector_gateway.py` | This file implements a ConnectorGateway that serves as a governance layer for connector invocatio… | `ConnectorGateway` |

---

See also: [Modules index](index.md) — every module in this run.
