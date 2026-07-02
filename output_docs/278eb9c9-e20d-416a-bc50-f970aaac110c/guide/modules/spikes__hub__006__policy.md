# Module — `spikes/HUB-006/policy`

_Domain hint: `Access control / policy enforcement for multi-tenant data connectors with data governance (residency, classification) concerns`_

## Responsibility

Provides an OPA (Open Policy Agent)-style policy engine for enforcing deny-by-default access control on tenant connector operations. It validates requests against allowed connectors, operations, regions, data classifications, and data residency requirements, returning structured policy decisions. This module appears isolated in the dependency graph, functioning as a standalone policy evaluation component within the HUB-006 spike.

## Public surface

- `PolicyDecision`
- `OPAPolicyEngine`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-006/policy/__init__.py` | This file serves as the package initializer for the policy module, making it a Python package. It… | — |
| `spikes/HUB-006/policy/opa_engine.py` | Implements an OPA-style policy engine (OPAPolicyEngine) that enforces deny-by-default access cont… | `PolicyDecision`, `OPAPolicyEngine` |

---

See also: [Modules index](index.md) — every module in this run.
