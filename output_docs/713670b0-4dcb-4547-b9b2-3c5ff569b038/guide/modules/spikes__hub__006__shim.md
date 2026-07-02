# Module — `spikes/HUB-006/shim`

_Domain hint: `API security / authentication gateway (auth mediation and threat validation for a connector hub)`_

## Responsibility

Provides a security shim layer for the HUB-006 spike that sits between clients and backend connectors, mediating authentication (OAuth, API keys, JWT via `AuthStrategyHandler`), filtering sensitive fields from responses (`ConfigurableResponseFilter`), and validating incoming requests against threats such as SQL/XSS injection, path traversal, rate abuse, and anomalies (`ThreatValidator`). It composes configuration from the `config` module and emits audit events plus retrieves secrets through `audit` and `vault` collaborators to enforce defense-in-depth at the security boundary.

## Public surface

- `AuthShim`
- `AuthStrategyHandler`
- `ConfigurableResponseFilter`
- `ThreatValidator`
- `ThreatLevel`

## Collaborators

- `config`
- `audit`
- `vault`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-006/shim/__init__.py` | This file serves as the package initializer for the 'shim' module, importing authentication shim… | — |
| `spikes/HUB-006/shim/auth_shim.py` | This file implements an authentication shim that mediates credentials between systems using confi… | `ConfigurableResponseFilter`, `AuthStrategyHandler`, `AuthShim` |
| `spikes/HUB-006/shim/threat_validator.py` | Implements a comprehensive threat validation system for analyzing incoming requests for security… | `ThreatLevel`, `ThreatValidator` |

---

See also: [Modules index](index.md) — every module in this run.
