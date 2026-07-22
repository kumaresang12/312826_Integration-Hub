# Module — `spikes/HUB-006/gateway`

_Domain hint: `API gateway / connector governance and policy enforcement`_

## Responsibility

Provides a governed entry point for connector invocations, orchestrating the request lifecycle including residency and authorization policy checks, authentication shim integration, connector execution, response filtering, and audit logging. This module is isolated in the dependency graph and serves as the top-level gateway composition point within the HUB-006 spike.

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
| `spikes/HUB-006/gateway/__init__.py` | This is an initialization file for the gateway package that exposes the connector gateway functio… | — |
| `spikes/HUB-006/gateway/connector_gateway.py` | This file implements a ConnectorGateway that acts as a governed entry point for connector invocat… | `ConnectorGateway` |

---

See also: [Modules index](index.md) — every module in this run.
