# Module — `spikes/HUB-006/shim` (LLD)

The `spikes/HUB-006/shim` module implements a security boundary between the hub and external connectors, mediating authentication, request validation, and response sanitization for all inbound and outbound traffic. Its public surface—`AuthShim`, `AuthStrategyHandler`, `ConfigurableResponseFilter`, `ThreatValidator`, and `ThreatLevel`—exposes capabilities for multi-strategy token generation (OAuth, API keys, JWT), PII filtering driven by configurable patterns, and defense-in-depth threat scoring across SQL injection, XSS, path traversal, rate limiting, and IP blocking. The module composes a single dependency on `config` to pull security policies and filter rules, keeping its fan-out minimal while emitting audit events at every boundary crossing.

With zero fan-in, `shim` currently acts as a leaf module despite its middleware semantics; no other module imports its authentication or filtering abstractions. This suggests either that the spike exists in isolation or that integration with a request-handling entrypoint has not yet landed. The three-file implementation—`__init__.py`, `auth_shim.py`, and `threat_validator.py`—separates token generation and response filtering from threat detection logic, though both remain tightly coupled to the configuration schema pulled from `config`.

For the complete file listing and per-file purpose statements, consult the Codebase Guide entry for `spikes/HUB-006/shim`.

_Domain hint: `Security / authentication middleware for a connector hub`_

## Responsibility

Implements a security shim that sits between the hub and external connectors, mediating authentication, request validation, and response sanitization. It generates tokens for multiple auth strategies (OAuth, API keys, JWT), filters PII from responses using configurable patterns, and performs defense-in-depth threat validation (SQL injection, XSS, path traversal, rate limiting, IP blocking) with threat scoring. All security boundary crossings emit audit events. It composes configuration from the `config` module while integrating internal helpers for vault access, auditing, and threat validation.

## At a glance

| Dimension | Value |
|---|---|
| Files | 3 |
| Public surface | 5 symbol(s) |
| Collaborators | 1 |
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
| `spikes/HUB-006/shim/__init__.py` | This file serves as the package initializer for the shim module, making it a Python package. It i… | — |
| `spikes/HUB-006/shim/auth_shim.py` | This file implements an authentication and security shim that mediates between the hub and extern… | `ConfigurableResponseFilter`, `AuthStrategyHandler`, `AuthShim` |
| `spikes/HUB-006/shim/threat_validator.py` | Provides a ThreatValidator class that implements defense-in-depth security validation for incomin… | `ThreatLevel`, `ThreatValidator` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__006__shim.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
