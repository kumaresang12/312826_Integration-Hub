# Module — `migrations/seed_data/demo02` (LLD)

The `migrations/seed_data/demo02` directory serves as a static fixture for initializing agent configurations in the demo02 demonstration environment, holding JSON seed data that orchestrates a set of specialized agents with their capabilities, API endpoints, and authentication metadata. With zero fan-in and zero fan-out, this module sits entirely outside the runtime dependency graph—no application code imports it, and it imports nothing in return. Its sole public surface, `agents.json`, is consumed by migration or seeding tooling at bootstrap time, not by the running system.

This isolation is typical of seed data modules, which exist to populate databases or configuration stores rather than to participate in call chains. Because no other module depends on `migrations/seed_data/demo02`, changes to the fixture format or agent definitions carry no ripple effect through the codebase, though they may break migration scripts if those expect a particular JSON schema. The module's responsibility is purely declarative—it defines *what* agents exist in demo02, leaving the *how* of instantiation to external bootstrap logic.

For the single file inside this module and its structural role in the migration hierarchy, consult the **Codebase Guide** entry for `migrations/seed_data/demo02`.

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
| `migrations/seed_data/demo02/agents.json` | Provides seed data for initializing agent configurations in the demo02 demonstration environment.… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/migrations__seed_data__demo02.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
