# Module — `spikes/HUB-006/shim`

_Domain hint: `Security / authentication and threat mediation layer for an integration hub`_

## Responsibility

Provides a security shim layer that mediates between external requests and backend connectors within the HUB-006 spike. It performs pre-flight threat validation (SQL injection, XSS, path traversal, rate limiting, behavioral anomalies via `ThreatValidator`), dispatches authentication strategies (OAuth password/JWT, API key) via `AuthStrategyHandler`, applies configurable PII/sensitive data filtering to responses through `ConfigurableResponseFilter`, and emits audit events at security boundaries. It composes configuration from the `config` module to drive filtering and auth strategy selection.

## Public surface

- `auth_shim`
- `ConfigurableResponseFilter`
- `AuthStrategyHandler`
- `AuthShim`
- `ThreatLevel`
- `ThreatValidator`

## Collaborators

- `config`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-006/shim/__init__.py` | This file serves as the package initializer for the 'shim' module, exposing authentication shim f… | `auth_shim` |
| `spikes/HUB-006/shim/auth_shim.py` | This file implements a security shim that mediates between external requests and backend connecto… | `ConfigurableResponseFilter`, `AuthStrategyHandler`, `AuthShim` |
| `spikes/HUB-006/shim/threat_validator.py` | This file provides a ThreatValidator class that performs comprehensive security validation on inc… | `ThreatLevel`, `ThreatValidator` |

---

See also: [Modules index](index.md) — every module in this run.
