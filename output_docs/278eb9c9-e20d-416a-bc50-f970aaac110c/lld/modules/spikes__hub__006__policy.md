# Module — `spikes/HUB-006/policy` (LLD)

The `spikes/HUB-006/policy` module implements an isolated policy evaluation engine for deny-by-default access control in multi-tenant data connector scenarios, handling tenant-level constraints around allowed connectors, operations, geographic regions, data classifications, and residency requirements. It exports two symbols—`PolicyDecision` and `OPAPolicyEngine`—from `opa_engine.py`, providing an OPA-inspired evaluation surface without external dependencies on the Open Policy Agent runtime. Because this module has zero fan-in and zero fan-out, it functions as a self-contained library within the HUB-006 spike, with no other modules depending on its policy decisions and no collaborators it calls into; this isolation suggests it may be intended for demonstration or as a candidate component awaiting integration into a broader authorization layer.

The public surface consists of a structured decision type and an engine class capable of validating requests against governance policies, but the absence of dependent modules means no code in the current substrate actually consumes these policy decisions. This coupling gap—common in spike work—implies that callers responsible for enforcing `PolicyDecision` outcomes have not yet been wired in, or that the module remains a proving ground for policy semantics before upstreaming. The two-file structure keeps initialization and engine logic separate without introducing layering concerns.

For the concrete file listing and per-file purpose summaries that situate `opa_engine.py` within the module's directory structure, see the Codebase Guide entry for `spikes/HUB-006/policy`.

_Domain hint: `Access control / policy enforcement for multi-tenant data connectors with data governance (residency, classification) concerns`_

## Responsibility

Provides an OPA (Open Policy Agent)-style policy engine for enforcing deny-by-default access control on tenant connector operations. It validates requests against allowed connectors, operations, regions, data classifications, and data residency requirements, returning structured policy decisions. This module appears isolated in the dependency graph, functioning as a standalone policy evaluation component within the HUB-006 spike.

## At a glance

| Dimension | Value |
|---|---|
| Files | 2 |
| Public surface | 2 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `PolicyDecision`
- `OPAPolicyEngine`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-006/policy/__init__.py` | This file serves as the package initializer for the policy module, making it a Python package. It… | — |
| `spikes/HUB-006/policy/opa_engine.py` | Implements an OPA-style policy engine (OPAPolicyEngine) that enforces deny-by-default access cont… | `PolicyDecision`, `OPAPolicyEngine` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__006__policy.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
