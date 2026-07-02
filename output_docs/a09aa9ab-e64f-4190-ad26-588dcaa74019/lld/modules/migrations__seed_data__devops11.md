# Module — `migrations/seed_data/devops11` (LLD)

The `migrations/seed_data/devops11` directory holds a single static data fixture—`agents.json`—that seeds the devops11 environment's agent registry during migrations or bootstrapping. Its responsibility is narrow and well-contained: it defines an orchestrator agent plus specialized agents (code generation, deployment, monitoring) with their capabilities, API endpoints, authentication methods, and metadata. The JSON file is the module's only public surface, consumed by migration scripts that hydrate the agent registry before the system starts orchestrating tasks.

This module has zero fan-in and zero fan-out; no other module depends on it directly, and it depends on nothing. It sits as a leaf node in the dependency graph, which is typical for seed data fixtures—values flow out into the runtime environment through migration tooling, not through compile-time imports. The isolation guarantees that changes to the devops11 agent configuration surface won't cascade through application logic, though it also means discovering which migration actually consumes `agents.json` requires tracing the migration runner's file-loading logic rather than following static import paths.

For the file-level breakdown of `migrations/seed_data/devops11`, see the corresponding entry in the Codebase Guide, which enumerates `agents.json` and its schema purpose.

_Domain hint: `DevOps agent orchestration / system seeding`_

## Responsibility

Provides seed data for initializing the devops11 environment's agent registry, defining an orchestrator agent alongside specialized agents (code generation, deployment, monitoring) with their capabilities, API endpoints, authentication methods, and metadata. This module is isolated in the dependency graph and serves as a static data fixture consumed during migrations or environment bootstrapping.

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
| `migrations/seed_data/devops11/agents.json` | Provides seed data for agent configurations in the devops11 environment, defining an orchestrator… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/migrations__seed_data__devops11.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
