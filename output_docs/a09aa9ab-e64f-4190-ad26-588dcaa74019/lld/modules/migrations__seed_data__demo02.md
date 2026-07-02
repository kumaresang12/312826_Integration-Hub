# Module — `migrations/seed_data/demo02` (LLD)

The `migrations/seed_data/demo02` module exists as a zero-dependency leaf in the codebase, supplying static JSON fixture data that defines orchestrator and specialized agent configurations for the demo02 demonstration environment. With fan-in and fan-out both at zero, this module sits entirely outside the compile-time dependency graph—no other module imports it, and it imports nothing. The single exported surface, `agents.json`, enumerates capabilities, API endpoints, authentication metadata, and other configuration attributes consumed by migration or seeding tooling during environment bootstrapping.

Because this module has no collaborators, its role is strictly declarative: it provides a snapshot of agent topology for demo02 without encoding any transformation logic or runtime behavior. The isolation ensures that changes to agent definitions in this fixture won't ripple through the dependency graph, though it also means discoverability relies on convention rather than compile-time references. Migration scripts or seed runners must know to read `migrations/seed_data/demo02/agents.json` by path, making the coupling implicit rather than explicit.

For the file inventory and detailed purpose statement, consult the Codebase Guide entry for `migrations/seed_data/demo02`, which enumerates the single JSON fixture and its schema-level responsibilities within the seeding pipeline.

_Domain hint: `Agent orchestration / demo environment seeding`_

## Responsibility

Provides seed data for the demo02 demonstration environment, defining a set of orchestrator and specialized agent configurations (including capabilities, API endpoints, authentication, and metadata) used to initialize the system during database migrations or environment bootstrapping. This module is isolated in the dependency graph, serving as static JSON fixture data consumed by migration or seeding tooling.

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
| `migrations/seed_data/demo02/agents.json` | This file contains seed data defining agent configurations for the demo02 demonstration environme… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/migrations__seed_data__demo02.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
