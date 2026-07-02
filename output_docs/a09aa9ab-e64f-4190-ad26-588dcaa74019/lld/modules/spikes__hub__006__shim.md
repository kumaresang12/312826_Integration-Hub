# Module — `spikes/HUB-006/shim` (LLD)

The `spikes/HUB-006/shim` module implements a security mediation layer that intercepts all external requests before they reach backend connectors, performing threat validation, authentication dispatch, and response filtering. Its public surface—`AuthShim`, `AuthStrategyHandler`, `ConfigurableResponseFilter`, `ThreatValidator`, and the `ThreatLevel` enum—provides a comprehensive gate for identifying SQL injection, XSS, path traversal, rate limit violations, and behavioral anomalies, while routing authentication tokens through OAuth password/JWT or API key strategies. The module exhibits fan-out of one to the `config` module, which supplies filtering rules and authentication strategy selectors; it has zero fan-in, positioning it as a leaf composition root within the HUB-006 spike that no other module depends upon.

This zero-fan-in characteristic signals that `shim` serves as an entry-point boundary rather than a reusable library: callers instantiate `AuthShim` directly at the HTTP ingress layer, and the threat validation and response filtering logic remains encapsulated. The three-file implementation (`__init__.py`, `auth_shim.py`, `threat_validator.py`) concentrates side-effect surfaces—audit event emission, credential lookup, PII redaction—behind a narrow interface, reducing the attack surface that downstream connectors must trust. Architects reviewing authentication flow or compliance posture will find the strategy dispatch and configurable filtering logic concentrated in `auth_shim.py`, while pre-flight checks live in `threat_validator.py`.

For the complete file manifest and per-file purpose statements, consult the Codebase Guide entry for `spikes/HUB-006/shim`.

_Domain hint: `Security / authentication and threat mediation layer for an integration hub`_

## Responsibility

Provides a security shim layer that mediates between external requests and backend connectors within the HUB-006 spike. It performs pre-flight threat validation (SQL injection, XSS, path traversal, rate limiting, behavioral anomalies via `ThreatValidator`), dispatches authentication strategies (OAuth password/JWT, API key) via `AuthStrategyHandler`, applies configurable PII/sensitive data filtering to responses through `ConfigurableResponseFilter`, and emits audit events at security boundaries. It composes configuration from the `config` module to drive filtering and auth strategy selection.

## At a glance

| Dimension | Value |
|---|---|
| Files | 3 |
| Public surface | 6 symbol(s) |
| Collaborators | 1 |
| Fan-in | 0 module(s) |
| Fan-out | 1 module(s) |

## Public surface

- `auth_shim`
- `ConfigurableResponseFilter`
- `AuthStrategyHandler`
- `AuthShim`
- `ThreatLevel`
- `ThreatValidator`

## Depends on

_Modules this one imports from. These are the surfaces this module relies on._

- [`config`](./config.md)

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-006/shim/__init__.py` | This file serves as the package initializer for the 'shim' module, exposing authentication shim f… | `auth_shim` |
| `spikes/HUB-006/shim/auth_shim.py` | This file implements a security shim that mediates between external requests and backend connecto… | `ConfigurableResponseFilter`, `AuthStrategyHandler`, `AuthShim` |
| `spikes/HUB-006/shim/threat_validator.py` | This file provides a ThreatValidator class that performs comprehensive security validation on inc… | `ThreatLevel`, `ThreatValidator` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__006__shim.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
