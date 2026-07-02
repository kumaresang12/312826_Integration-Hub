# Module — `spikes/HUB-006/policy` (LLD)

The `spikes/HUB-006/policy` module implements an OPA-like policy engine for tenant-specific authorization of connector invocations, exposing `OPAPolicyEngine`, `PolicyDecision`, and the `opa_engine` symbol through its public surface. This module enforces deny-by-default authorization with allowlists that govern which connectors, operations, regions, and data classifications a tenant may access, returning structured policy decisions for downstream enforcement. With a fan-in and fan-out of zero, the module has no graph-tracked collaborators—neither producing for nor consuming from any other module in the codebase—indicating it exists as an isolated prototype within the HUB-006 spike rather than integrated into production flows.

The absence of dependency or dependent modules signals that `policy` operates as a leaf-like exploration artifact, its public surface unexploited by any calling code and its implementation relying on no sibling modules. This isolation is consistent with spike work: the policy engine can be evaluated, tested, and iterated without coupling to the broader system architecture. If HUB-006 graduates from spike to production feature, expect this module to acquire dependents (services invoking `OPAPolicyEngine.evaluate`) and dependencies (configuration sources, logging, tenant metadata providers).

For the two files composing this module and their individual purposes, see the Codebase Guide entry for `spikes/HUB-006/policy`.

_Domain hint: `Authorization / policy enforcement for multi-tenant connector invocations`_

## Responsibility

Provides an OPA-like (Open Policy Agent) policy engine for tenant-specific authorization of connector invocations. Enforces deny-by-default authorization with allowlists governing which connectors, operations, regions, and data classifications a tenant may access, returning structured policy decisions. This module appears isolated (no graph-tracked producers or consumers), suggesting it is a standalone spike/prototype exploring policy enforcement for the HUB-006 initiative.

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
| `spikes/HUB-006/policy/__init__.py` | This is a package initialization file that exposes the OPA (Open Policy Agent) engine functionali… | `opa_engine` |
| `spikes/HUB-006/policy/opa_engine.py` | This file implements an OPA-like policy engine for tenant-specific authorization of connector inv… | `PolicyDecision`, `OPAPolicyEngine` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__006__policy.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
