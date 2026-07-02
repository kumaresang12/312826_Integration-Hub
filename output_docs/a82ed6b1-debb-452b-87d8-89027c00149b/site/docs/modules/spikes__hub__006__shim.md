# Module — `spikes/HUB-006/shim`

_Domain hint: `Security / authentication middleware for a connector hub`_

## Responsibility

Implements a security shim that sits between the hub and external connectors, mediating authentication, request validation, and response sanitization. It generates tokens for multiple auth strategies (OAuth, API keys, JWT), filters PII from responses using configurable patterns, and performs defense-in-depth threat validation (SQL injection, XSS, path traversal, rate limiting, IP blocking) with threat scoring. All security boundary crossings emit audit events. It composes configuration from the `config` module while integrating internal helpers for vault access, auditing, and threat validation.

## Public surface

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
| `spikes/HUB-006/shim/__init__.py` | This file serves as the package initializer for the shim module, making it a Python package. It i… | — |
| `spikes/HUB-006/shim/auth_shim.py` | This file implements an authentication and security shim that mediates between the hub and extern… | `ConfigurableResponseFilter`, `AuthStrategyHandler`, `AuthShim` |
| `spikes/HUB-006/shim/threat_validator.py` | Provides a ThreatValidator class that implements defense-in-depth security validation for incomin… | `ThreatLevel`, `ThreatValidator` |

---

See also: [Modules index](index.md) — every module in this run.
