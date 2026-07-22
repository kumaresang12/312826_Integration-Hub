# Module — `spikes/HUB-006/policy`

_Domain hint: `Access control / policy enforcement for multi-tenant connector governance`_

## Responsibility

Implements the policy evaluation subsystem for the HUB-006 spike, providing an OPA-style (Open Policy Agent) policy engine that enforces deny-by-default access control for tenant connector invocations. It performs allowlist checks, restriction enforcement, and data residency validation, exposing its API via the package `__init__.py`. The module is currently isolated in the dependency graph, meaning it stands alone without importing from or being imported by other tracked modules.

## Public surface

- `PolicyDecision`
- `OPAPolicyEngine`
- `opa_engine`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-006/policy/__init__.py` | This is an initialization file for the policy package that exposes the OPA (Open Policy Agent) en… | `opa_engine` |
| `spikes/HUB-006/policy/opa_engine.py` | Implements an OPA-like policy engine that enforces deny-by-default access control for tenant conn… | `PolicyDecision`, `OPAPolicyEngine` |

---

See also: [Modules index](index.md) — every module in this run.
