# Module — `spikes/HUB-006/policy` (LLD)

The `spikes/HUB-006/policy` module provides deny-by-default policy enforcement for connector invocations through an Open Policy Agent integration, evaluating tenant-specific rules that govern connector allowlists, operation permissions, region restrictions, data classification limits, and data residency. With a public surface of three exported symbols—`opa_engine`, `PolicyDecision`, and `OPAPolicyEngine`—the module exposes both the engine class and its decision type, making the authorization contract explicit. However, the substrate reveals zero fan-in and zero fan-out: no other module in the system currently depends on this policy capability, nor does this module depend on peer code within the project.

This isolation is consistent with spike taxonomy—HUB-006 appears to be a self-contained prototype exploring policy-as-code patterns before integration. The absence of inbound edges means no production workflows yet delegate authorization to `OPAPolicyEngine`, and the lack of outbound dependencies signals that the spike does not yet compose with authentication, tenant context, or connector lifecycle modules. For a reader assessing production readiness, this fan-in gap is the critical constraint: the engine exists but has no caller, so integration risk remains unvalidated.

The Codebase Guide entry for `spikes/HUB-006/policy` lists both files in the module—`__init__.py` and `opa_engine.py`—and describes their internal structure in greater detail.

_Domain hint: `Policy enforcement / authorization and governance for multi-tenant connector invocations (data residency, classification, compliance)`_

## Responsibility

Provides policy enforcement for connector invocations via an Open Policy Agent (OPA) integration. Implements deny-by-default evaluation of tenant-specific policies covering connector allowlists, operation permissions, region restrictions, data classification limits, and data residency validation. This module is currently isolated (no intra-project fan-in or fan-out), suggesting it is a self-contained spike prototype for HUB-006.

## At a glance

| Dimension | Value |
|---|---|
| Files | 2 |
| Public surface | 3 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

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

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__006__policy.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
