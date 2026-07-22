# Module — `migrations/seed_data/demo02` (LLD)

Module `migrations/seed_data/demo02` is a leaf data asset containing agent configuration seed data for the demo02 environment. Its sole export, `agents.json`, defines a suite of specialized AI agent configurations—orchestrator, architect, analyst, coder, devops, data engineer, security, tester, UX designer, product manager, and others—consumed by the migration or seeding pipeline to populate the system's data store. With zero fan-in and zero fan-out, this module has no code dependencies and is not imported by any other module in the codebase; it exists purely as static configuration consumed at deployment or initialization time.

The public surface consists of a single JSON file, making this a straightforward data-only module with no runtime collaborators. Because no modules depend on it within the static import graph, discoverability relies on external orchestration—typically a migration runner or seed script that reads `migrations/seed_data/demo02` by convention. This isolation is typical for environment-specific seed data, though it does mean that changes to the agent schema may not surface errors until the seeding process executes.

For the full file listing and on-disk structure, see the Codebase Guide entry for `migrations/seed_data/demo02`.

_Domain hint: `AI agent configuration seed data for a multi-agent orchestration platform`_

## Responsibility

Provides seed data for the 'demo02' environment, containing JSON-defined configurations for a suite of specialized AI agents (orchestrator, architect, analyst, coder, devops, data engineer, security, tester, UX designer, product manager, etc.). This module is consumed by the migration/seeding pipeline to populate agent definitions into the system's data store for the demo02 setup; it is a leaf data asset with no code dependencies.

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
| `migrations/seed_data/demo02/agents.json` | Provides seed data for the 'demo02' environment containing configuration definitions for multiple… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/migrations__seed_data__demo02.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
