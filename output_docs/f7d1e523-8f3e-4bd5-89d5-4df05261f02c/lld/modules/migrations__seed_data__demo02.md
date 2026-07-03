# Module — `migrations/seed_data/demo02` (LLD)

The `migrations/seed_data/demo02` module is a leaf configuration node in the dependency graph, carrying the responsibility of supplying agent seed data for the demo02 deployment environment. With zero fan-in and zero fan-out, it functions purely as a static data repository consumed by external migration tooling rather than other modules in the codebase—its public surface consists solely of `agents.json`, which declares specialized agents with their capabilities, API endpoints, runtime parameters, and authentication credentials.

This isolation is typical for environment-specific seed data: no collaborators depend on it programmatically, and it depends on no other modules. The absence of dependency edges means engineers modifying `agents.json` can do so without ripple effects, though they must understand the schema expectations of whichever migration runner ingests this file. The module's single-file structure and zero coupling make it trivial to version-control separate demo configurations or swap seed sets without touching application logic.

For the complete file listing and any schema documentation, consult the Codebase Guide entry for `migrations/seed_data/demo02`.

_Domain hint: `Database migrations / seed data for agent configuration in a demo deployment environment`_

## Responsibility

Provides seed data for the demo02 environment, defining a set of specialized agents with their capabilities, API endpoints, runtime parameters, and authentication credentials used to initialize/populate the system during migrations. This module is isolated in the dependency graph and functions purely as static configuration input consumed by migration/seeding tooling.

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
| `migrations/seed_data/demo02/agents.json` | Provides seed data configuration for multiple specialized agents in the demo02 environment, defin… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/migrations__seed_data__demo02.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
