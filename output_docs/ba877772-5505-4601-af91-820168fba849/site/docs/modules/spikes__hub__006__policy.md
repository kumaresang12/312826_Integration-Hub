# Module — `spikes/HUB-006/policy`

_Domain hint: `Policy enforcement / authorization and governance for multi-tenant connector invocations (data residency, classification, compliance)`_

## Responsibility

Provides policy enforcement for connector invocations via an Open Policy Agent (OPA) integration. Implements deny-by-default evaluation of tenant-specific policies covering connector allowlists, operation permissions, region restrictions, data classification limits, and data residency validation. This module is currently isolated (no intra-project fan-in or fan-out), suggesting it is a self-contained spike prototype for HUB-006.

## Public surface

- `opa_engine`
- `PolicyDecision`
- `OPAPolicyEngine`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-006/policy/__init__.py` | This file serves as the package initializer for the policy module, exposing the OPA (Open Policy… | `opa_engine` |
| `spikes/HUB-006/policy/opa_engine.py` | This file implements an Open Policy Agent (OPA) integration for deny-by-default policy enforcemen… | `PolicyDecision`, `OPAPolicyEngine` |

---

See also: [Modules index](index.md) — every module in this run.
