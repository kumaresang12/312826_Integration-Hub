# Module — `spikes/HUB-006/shim` (LLD)

The `spikes/HUB-006/shim` module acts as a security and authentication gateway that interposes between connectors and external services, mediating every outbound request through pluggable auth strategies—OAuth password, API key, or OAuth JWT—and scrubbing sensitive fields from responses via `ConfigurableResponseFilter`. With zero fan-in and fan-out of one, this is a leaf module that depends solely on `config` for runtime parameters yet remains uncalled by any other module in the codebase, signaling it may be an experimental spike rather than an integrated component. The public surface exposes six symbols: the `auth_shim` function as entry point, three handler classes (`AuthStrategyHandler`, `AuthShim`, `ThreatValidator`), an enumeration `ThreatLevel`, and the response filter, all of which converge to emit audit events at security boundaries while consuming configuration from the shared `config` module.

The threat validation layer inside `threat_validator.py` inspects inbound payloads for SQL injection, XSS, path traversal, rate-limit violations, oversized payloads, and behavioral anomalies before requests reach downstream systems, making this module the canonical chokepoint for request-time security enforcement. Because no other module imports from `shim`, its guardrails currently protect only the code paths exercised within this spike; production integration would require explicit fan-in from connector orchestration. For the three files that implement the auth strategies, response filtering rules, and threat detection heuristics, consult the Codebase Guide entry for `spikes/HUB-006/shim`.

_Domain hint: `Security / authentication and threat mitigation gateway for connector integrations`_

## Responsibility

Provides an authentication shim layer that sits between connectors and external services, mediating requests through pluggable auth strategies (OAuth password, API key, OAuth JWT), filtering sensitive data from responses via configurable rules, and validating incoming requests for security threats (SQL injection, XSS, path traversal, rate limiting, payload size, anomalies) before they reach downstream systems. It emits audit events at security boundaries and consumes configuration from the `config` module.

## At a glance

| Dimension | Value |
|---|---|
| Files | 3 |
| Public surface | 6 symbol(s) |
| Collaborators | 3 |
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
| `spikes/HUB-006/shim/__init__.py` | This is an initialization file for the shim package that exposes authentication shim functionalit… | `auth_shim` |
| `spikes/HUB-006/shim/auth_shim.py` | This file implements an authentication shim layer that mediates between connectors and external s… | `ConfigurableResponseFilter`, `AuthStrategyHandler`, `AuthShim` |
| `spikes/HUB-006/shim/threat_validator.py` | This file implements security threat validation for incoming requests by detecting SQL injection,… | `ThreatLevel`, `ThreatValidator` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__006__shim.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
