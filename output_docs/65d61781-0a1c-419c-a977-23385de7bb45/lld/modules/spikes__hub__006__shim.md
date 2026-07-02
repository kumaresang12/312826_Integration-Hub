# Module — `spikes/HUB-006/shim` (LLD)

The `spikes/HUB-006/shim` module serves as a security and authentication shim layer that mediates credentials between upstream callers and downstream connectors, composing pluggable `AuthStrategyHandler` strategies (OAuth password/JWT, API keys) within `AuthShim` alongside a `ConfigurableResponseFilter` for PII redaction. With zero fan-in and fan-out of one (into `config`), this module sits at the system's security boundary—no internal modules depend on it, positioning it as a potential composition root or integration point for the spike. Its `ThreatValidator` enforces defense-in-depth checks (SQL injection, XSS, path traversal, rate limiting, anomaly and payload size detection) and emits audit events, while external collaborations with `vault` and `audit` services handle secret retrieval and security event logging.

The public surface exposes five symbols: `AuthShim`, `AuthStrategyHandler`, `ConfigurableResponseFilter`, `ThreatValidator`, and `ThreatLevel`. The single inbound dependency on `config` supplies shim-specific configuration, keeping the side-effect surface well isolated to the two external service integrations. The three Python files inside (`__init__.py`, `auth_shim.py`, `threat_validator.py`) partition concerns cleanly—authentication strategy composition in one, threat validation logic in another—with no degraded artifacts.

For the complete file inventory and per-file purpose statements, see the Codebase Guide entry for `spikes/HUB-006/shim`.

_Domain hint: `Security / authentication middleware for connector/hub integration`_

## Responsibility

Provides an authentication and security shim layer that mediates credentials between upstream callers and downstream connectors. It composes an `AuthShim` (with pluggable `AuthStrategyHandler` strategies for OAuth password/JWT and API keys, plus a `ConfigurableResponseFilter` for PII redaction) with a `ThreatValidator` that enforces defense-in-depth checks (SQL injection, XSS, path traversal, rate limiting, anomaly and payload size detection) and emits audit events at security boundaries. Depends on `config` for shim configuration, and integrates with external `vault` and `audit` services for secret retrieval and security event logging.

## At a glance

| Dimension | Value |
|---|---|
| Files | 3 |
| Public surface | 5 symbol(s) |
| Collaborators | 3 |
| Fan-in | 0 module(s) |
| Fan-out | 1 module(s) |

## Public surface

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
| `spikes/HUB-006/shim/__init__.py` | This is a package initialization file that serves as the entry point for the 'shim' module. It im… | — |
| `spikes/HUB-006/shim/auth_shim.py` | This file implements an authentication shim that mediates credentials between systems, handling m… | `ConfigurableResponseFilter`, `AuthStrategyHandler`, `AuthShim` |
| `spikes/HUB-006/shim/threat_validator.py` | This file implements a ThreatValidator class that provides defense-in-depth security validation f… | `ThreatLevel`, `ThreatValidator` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__006__shim.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
