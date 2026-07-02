# Module — `spikes/HUB-006/shim`

_Domain hint: `Security / authentication and threat validation boundary for a connector hub`_

## Responsibility

Implements a security shim layer that sits between clients and connectors, providing configuration-driven authentication strategies (OAuth, API keys, JWT), PII/sensitive data redaction on responses, and pre-request threat validation (SQL injection, XSS, path traversal, rate limiting, IP blocking). It composes configuration from the `config` module to drive its auth and filtering behavior, and emits audit events for security compliance.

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
| `spikes/HUB-006/shim/__init__.py` | This is a package initialization file for the 'shim' module. It imports authentication shim funct… | `auth_shim` |
| `spikes/HUB-006/shim/auth_shim.py` | This file implements an authentication and security boundary layer (shim) for connectors, handlin… | `ConfigurableResponseFilter`, `AuthStrategyHandler`, `AuthShim` |
| `spikes/HUB-006/shim/threat_validator.py` | This file implements a comprehensive security validation layer that analyzes incoming requests fo… | `ThreatLevel`, `ThreatValidator` |

---

See also: [Modules index](index.md) — every module in this run.
