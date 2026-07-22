# Module — `migrations/seed_data/demo01` (LLD)

The `migrations/seed_data/demo01` directory holds tenant-specific bootstrap fixtures with zero runtime coupling—it exports a single static data file, `agents.json`, and neither depends on nor is depended upon by any other module in the system (fan-in and fan-out both zero). This isolation is intentional: the JSON declares two initial agent records—'Polymorphic Agent' as orchestrator and 'Blueprint Architect'—complete with capabilities, runtime settings, and API endpoints, but the module itself remains inert until an external migration or seeding process reads and applies the data. The absence of code collaborators reinforces its role as pure fixture material rather than executable logic.

Because this module sits outside the runtime dependency graph, it imposes no coupling risk and requires no internal refactoring as the codebase evolves; changes here affect only the initial state of the demo01 tenant. Readers seeking the full file inventory and line-level purpose statements should consult the **Codebase Guide** entry for `migrations/seed_data/demo01`, which enumerates each asset and its seeding contract.

_Domain hint: `Database migrations / tenant seed data for a multi-agent orchestration platform`_

## Responsibility

Provides static seed data for the 'demo01' tenant, specifically declaring initial agent records ('Polymorphic Agent' orchestrator and 'Blueprint Architect') with their capabilities, runtime settings, and API endpoint configurations. This module is isolated in the dependency graph, serving purely as bootstrap/fixture data consumed by an external migration or seeding process.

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
| `migrations/seed_data/demo01/agents.json` | Provides seed data configuration for agents in the demo01 tenant, defining two agents: a 'Polymor… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/migrations__seed_data__demo01.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
