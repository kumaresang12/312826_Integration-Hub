# Module — `spikes/HUB-006/shim`

_Domain hint: `Security / authentication middleware for connector/hub integration`_

## Responsibility

Provides an authentication and security shim layer that mediates credentials between upstream callers and downstream connectors. It composes an `AuthShim` (with pluggable `AuthStrategyHandler` strategies for OAuth password/JWT and API keys, plus a `ConfigurableResponseFilter` for PII redaction) with a `ThreatValidator` that enforces defense-in-depth checks (SQL injection, XSS, path traversal, rate limiting, anomaly and payload size detection) and emits audit events at security boundaries. Depends on `config` for shim configuration, and integrates with external `vault` and `audit` services for secret retrieval and security event logging.

## Public surface

- `ConfigurableResponseFilter`
- `AuthStrategyHandler`
- `AuthShim`
- `ThreatLevel`
- `ThreatValidator`

## Collaborators

- `config`
- `audit`
- `vault`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-006/shim/__init__.py` | This is a package initialization file that serves as the entry point for the 'shim' module. It im… | — |
| `spikes/HUB-006/shim/auth_shim.py` | This file implements an authentication shim that mediates credentials between systems, handling m… | `ConfigurableResponseFilter`, `AuthStrategyHandler`, `AuthShim` |
| `spikes/HUB-006/shim/threat_validator.py` | This file implements a ThreatValidator class that provides defense-in-depth security validation f… | `ThreatLevel`, `ThreatValidator` |

---

See also: [Modules index](index.md) — every module in this run.
