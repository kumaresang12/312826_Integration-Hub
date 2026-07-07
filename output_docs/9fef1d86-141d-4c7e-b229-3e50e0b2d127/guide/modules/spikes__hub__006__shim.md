# Module — `spikes/HUB-006/shim`

_Domain hint: `Security / authentication and threat mitigation gateway for connector integrations`_

## Responsibility

Provides an authentication shim layer that sits between connectors and external services, mediating requests through pluggable auth strategies (OAuth password, API key, OAuth JWT), filtering sensitive data from responses via configurable rules, and validating incoming requests for security threats (SQL injection, XSS, path traversal, rate limiting, payload size, anomalies) before they reach downstream systems. It emits audit events at security boundaries and consumes configuration from the `config` module.

## Public surface

- `auth_shim`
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
| `spikes/HUB-006/shim/__init__.py` | This is an initialization file for the shim package that exposes authentication shim functionalit… | `auth_shim` |
| `spikes/HUB-006/shim/auth_shim.py` | This file implements an authentication shim layer that mediates between connectors and external s… | `ConfigurableResponseFilter`, `AuthStrategyHandler`, `AuthShim` |
| `spikes/HUB-006/shim/threat_validator.py` | This file implements security threat validation for incoming requests by detecting SQL injection,… | `ThreatLevel`, `ThreatValidator` |

---

See also: [Modules index](index.md) — every module in this run.
