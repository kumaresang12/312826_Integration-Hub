# Module — `spikes/HUB-006/shim` (LLD)

The `spikes/HUB-006/shim` module establishes a security boundary between clients and downstream connectors, enforcing authentication, threat validation, and response redaction before any request reaches backend systems. It exports six symbols—`AuthShim`, `AuthStrategyHandler`, `ConfigurableResponseFilter`, `ThreatValidator`, `ThreatLevel`, and the `auth_shim` function—that together provide configuration-driven OAuth/API key/JWT flows, pre-request checks for SQL injection and XSS patterns, rate limiting, IP blocklisting, and PII scrubbing on outbound responses. With zero fan-in and a single dependency on `config`, this module sits as a leaf in the architecture's layering, consuming authentication and filtering policies from the configuration layer without being depended upon by any other module in the codebase.

The public surface splits cleanly: `AuthShim` and `AuthStrategyHandler` handle credential validation and token issuance, `ConfigurableResponseFilter` redacts sensitive fields from connector replies, and `ThreatValidator` plus its `ThreatLevel` enum gate requests based on pattern matching and behavioral rules. Because no other module depends on `shim`, it represents a terminal security checkpoint rather than a reusable middleware layer; this keeps the blast radius of authentication logic contained but may complicate reuse if a second hub spike needs similar protections. The sole collaborator `config` supplies runtime policies, meaning changes to auth strategy or threat rules require only configuration updates, not code changes within this boundary.

For the three files inside this module—including `auth_shim.py` and `threat_validator.py`—consult the **Codebase Guide** entry for `spikes/HUB-006/shim`, which enumerates each file's purpose and internal structure.

_Domain hint: `Security / authentication and threat validation boundary for a connector hub`_

## Responsibility

Implements a security shim layer that sits between clients and connectors, providing configuration-driven authentication strategies (OAuth, API keys, JWT), PII/sensitive data redaction on responses, and pre-request threat validation (SQL injection, XSS, path traversal, rate limiting, IP blocking). It composes configuration from the `config` module to drive its auth and filtering behavior, and emits audit events for security compliance.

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
| `spikes/HUB-006/shim/__init__.py` | This is a package initialization file for the 'shim' module. It imports authentication shim funct… | `auth_shim` |
| `spikes/HUB-006/shim/auth_shim.py` | This file implements an authentication and security boundary layer (shim) for connectors, handlin… | `ConfigurableResponseFilter`, `AuthStrategyHandler`, `AuthShim` |
| `spikes/HUB-006/shim/threat_validator.py` | This file implements a comprehensive security validation layer that analyzes incoming requests fo… | `ThreatLevel`, `ThreatValidator` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__006__shim.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
