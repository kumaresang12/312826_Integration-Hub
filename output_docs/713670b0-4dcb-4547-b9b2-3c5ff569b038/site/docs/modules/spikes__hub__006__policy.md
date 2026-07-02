# Module — `spikes/HUB-006/policy`

_Domain hint: `Access control / policy enforcement for connector invocations in a data hub / integration platform`_

## Responsibility

Provides an OPA (Open Policy Agent) style policy engine for the HUB-006 spike, enforcing deny-by-default access control on connector invocations. It manages per-tenant allowlists and evaluates policy checks such as data residency verification before permitting operations. This module appears isolated within the spike and is exposed via the package's `__init__.py` for consumption by other spike components.

## Public surface

- `opa_engine`
- `PolicyDecision`
- `OPAPolicyEngine`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-006/policy/__init__.py` | This is a package initialization file that exposes the OPA (Open Policy Agent) engine functionali… | `opa_engine` |
| `spikes/HUB-006/policy/opa_engine.py` | Implements an OPA (Open Policy Agent) style policy engine that enforces deny-by-default access co… | `PolicyDecision`, `OPAPolicyEngine` |

---

See also: [Modules index](index.md) — every module in this run.
