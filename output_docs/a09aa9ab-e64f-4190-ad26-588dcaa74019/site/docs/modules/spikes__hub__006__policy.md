# Module — `spikes/HUB-006/policy`

_Domain hint: `Authorization / policy enforcement for multi-tenant connector invocations`_

## Responsibility

Provides an OPA-like (Open Policy Agent) policy engine for tenant-specific authorization of connector invocations. Enforces deny-by-default authorization with allowlists governing which connectors, operations, regions, and data classifications a tenant may access, returning structured policy decisions. This module appears isolated (no graph-tracked producers or consumers), suggesting it is a standalone spike/prototype exploring policy enforcement for the HUB-006 initiative.

## Public surface

- `opa_engine`
- `PolicyDecision`
- `OPAPolicyEngine`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-006/policy/__init__.py` | This is a package initialization file that exposes the OPA (Open Policy Agent) engine functionali… | `opa_engine` |
| `spikes/HUB-006/policy/opa_engine.py` | This file implements an OPA-like policy engine for tenant-specific authorization of connector inv… | `PolicyDecision`, `OPAPolicyEngine` |

---

See also: [Modules index](index.md) — every module in this run.
