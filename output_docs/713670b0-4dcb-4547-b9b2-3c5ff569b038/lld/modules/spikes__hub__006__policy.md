# Module — `spikes/HUB-006/policy` (LLD)

The `spikes/HUB-006/policy` module implements an Open Policy Agent style policy engine that enforces deny-by-default access control over connector invocations, managing per-tenant allowlists and evaluating constraints like data residency before permitting operations. Its public surface—`opa_engine`, `PolicyDecision`, and `OPAPolicyEngine`—is deliberately narrow, exposing just the engine factory and decision type needed by spike consumers. With zero fan-in and zero fan-out to other tracked modules, this component functions as an isolated leaf within the HUB-006 spike; it neither depends on collaborators outside its directory nor serves modules beyond the spike boundary, suggesting it was built for demonstration or prototyping rather than integration into the broader system.

The package's `__init__.py` gates access to the single implementation file `opa_engine.py`, which houses both the engine logic and the decision model. This choice keeps the policy enforcement surface compact but couples the module's interface tightly to a single file, meaning any evolution of policy semantics or addition of rule types will ripple through the same namespace. The absence of external collaborators implies that tenant configuration, residency metadata, and invocation context are either passed as arguments or fetched via side effects internal to the engine—details that merit review when assessing testability and reuse beyond the spike.

For the full file listing and declared purpose of each component, consult the **Codebase Guide** entry for `spikes/HUB-006/policy`.

_Domain hint: `Access control / policy enforcement for connector invocations in a data hub / integration platform`_

## Responsibility

Provides an OPA (Open Policy Agent) style policy engine for the HUB-006 spike, enforcing deny-by-default access control on connector invocations. It manages per-tenant allowlists and evaluates policy checks such as data residency verification before permitting operations. This module appears isolated within the spike and is exposed via the package's `__init__.py` for consumption by other spike components.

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
| `spikes/HUB-006/policy/opa_engine.py` | Implements an OPA (Open Policy Agent) style policy engine that enforces deny-by-default access co… | `PolicyDecision`, `OPAPolicyEngine` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__006__policy.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
