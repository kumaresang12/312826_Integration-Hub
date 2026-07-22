# Module — `migrations/seed_data/devops11` (LLD)

The `migrations/seed_data/devops11` module is a zero-dependency leaf carrying static seed configuration for a complete roster of AI agents in the devops11 environment. With fan-in and fan-out both at zero, this directory sits entirely outside the runtime call graph; its sole export—`agents.json`—is read by migration or bootstrap tooling during system initialization to populate agent records for orchestrator, architect, analyst, coder, devops, data engineer, security, tester, UX designer, product manager, and other specialized roles. Because no other module imports from it and it imports nothing, changes here are isolated to schema evolution and the downstream consumers that parse the JSON payload.

The public surface consists only of the single data file, reflecting the module's nature as a declarative fixture rather than executable code. Engineers working on agent onboarding or environment provisioning should treat this as the authoritative specification for the devops11 agent lineup; any discrepancy between the seed data and runtime agent behavior signals either stale configuration or a drift in the loading logic elsewhere in the codebase.

For a file-level breakdown of this module—including the full schema shape of `agents.json`—refer to the **Codebase Guide** entry for `migrations/seed_data/devops11`.

_Domain hint: `DevOps / AI agent orchestration seed configuration`_

## Responsibility

Provides static seed data for the 'devops11' environment, defining a roster of AI agent configurations (orchestrator, architect, analyst, coder, devops, data engineer, security, tester, UX designer, product manager, and other specialized roles). This module is isolated in the dependency graph and serves as an initialization payload consumed by migration or bootstrap tooling to populate agent records.

## At a glance

| Dimension | Value |
|---|---|
| Files | 1 |
| Public surface | 1 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `agents.json`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `migrations/seed_data/devops11/agents.json` | Provides seed data defining multiple AI agent configurations for the 'devops11' environment, incl… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/migrations__seed_data__devops11.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
