# Module — `spikes/HUB-006/gateway`

_Domain hint: `Data governance / policy-enforced connector mediation for compliance (likely part of a data hub or integration platform spike)`_

## Responsibility

Provides a mediating gateway layer that intercepts all connector requests to enforce governance controls before they reach downstream connectors. The `ConnectorGateway` composes policy enforcement (residency and OPA checks), authentication token exchange via a shim, response filtering, and audit trail recording — centralizing compliance and security concerns for connector interactions. The module is currently isolated in the dependency graph (spike code), integrating internally with `audit`, `policy`, `shim`, and `connectors` submodules.

## Public surface

- `ConnectorGateway`
- `connector_gateway`

## Collaborators

- `audit`
- `policy`
- `shim`
- `connectors`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-006/gateway/__init__.py` | This is an initialization file for the gateway package that exposes the connector gateway module.… | `connector_gateway` |
| `spikes/HUB-006/gateway/connector_gateway.py` | This file implements a gateway that mediates all connector requests by enforcing policy checks (r… | `ConnectorGateway` |

---

See also: [Modules index](index.md) — every module in this run.
