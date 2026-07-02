# Module — `spikes/HUB-006/policy`

_Domain hint: `Authorization / policy enforcement for multi-tenant systems`_

## Responsibility

Provides an authorization policy engine module implementing deny-by-default access control via an OPA (Open Policy Agent) style evaluator. It exposes policy decision primitives for validating tenant operations against connector access, operations, regions, and data classifications. The module is currently isolated in the dependency graph with no internal consumers or dependencies.

## Public surface

- `opa_engine`
- `PolicyDecision`
- `OPAPolicyEngine`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-006/policy/__init__.py` | This is a package initialization file that exposes the OPA (Open Policy Agent) engine functionali… | `opa_engine` |
| `spikes/HUB-006/policy/opa_engine.py` | This file implements an OPA (Open Policy Administration) policy engine that enforces deny-by-defa… | `PolicyDecision`, `OPAPolicyEngine` |

---

See also: [Modules index](index.md) — every module in this run.
