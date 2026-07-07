# Module — `spikes/HUB-006/policy` (LLD)

The `spikes/HUB-006/policy` module implements the policy evaluation subsystem for the HUB-006 spike, exposing an OPA-style engine that enforces deny-by-default access control over tenant connector invocations through allowlist checks, restriction enforcement, and data residency validation. Its public surface—`PolicyDecision`, `OPAPolicyEngine`, and the `opa_engine` convenience export—is made available through the package `__init__.py`, providing a deliberate façade for callers who need deterministic authorization decisions. The engine itself lives in `opa_engine.py`, encapsulating the rule evaluation logic without leaking internal data structures.

Currently the module exhibits zero fan-in and zero fan-out, meaning no other tracked module imports from it and it imports from none in turn. This isolation is typical of a spike module: the design explores a policy subsystem in a sandbox before integration work binds it into the request path of a composition root or middleware layer. The absence of dependents suggests that either the spike has not yet reached the wiring phase, or the policy engine is invoked only from untracked orchestration code outside the module graph. As a result, you won't find call-site evidence or coupling constraints documented here—only the self-contained contract the engine offers once a dependent appears.

For the complete file inventory and per-file purpose statements, consult the **Codebase Guide** entry for `spikes/HUB-006/policy`.

_Domain hint: `Access control / policy enforcement for multi-tenant connector governance`_

## Responsibility

Implements the policy evaluation subsystem for the HUB-006 spike, providing an OPA-style (Open Policy Agent) policy engine that enforces deny-by-default access control for tenant connector invocations. It performs allowlist checks, restriction enforcement, and data residency validation, exposing its API via the package `__init__.py`. The module is currently isolated in the dependency graph, meaning it stands alone without importing from or being imported by other tracked modules.

## At a glance

| Dimension | Value |
|---|---|
| Files | 2 |
| Public surface | 3 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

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

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__006__policy.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
