# Module — `migrations/seed_data/uat01` (LLD)

The `migrations/seed_data/uat01` module is a zero-dependency, zero-dependent leaf in the module graph, holding environment-specific seed data for the uat01 tenant. Its responsibility is narrowly scoped: to define initial agent configurations (orchestrator, architect, developer, tester, devops) and tenant-level settings—LLM cache options, MCP server endpoints, fallback behavior, agentic mode, and allowed AI models—in a form consumable by migration or bootstrapping tooling. With fan-in and fan-out both at zero, this module is effectively an inert data payload; no application code imports it directly, and it imports nothing in return.

The public surface consists of `agents.json` and `tenant_configs.json`, which together encode the declarative state that seeding scripts will parse and load into the uat01 environment. Because this module is isolated from the rest of the codebase, changes here will not ripple to collaborators, but they will affect the runtime behavior of any system instance bootstrapped from these files. The absence of degraded files and the tight file count (five entries) suggest a well-contained, version-controlled snapshot of environment configuration.

For a complete file listing and further context on how this module fits into the broader migration strategy, consult the Codebase Guide entry for `migrations/seed_data/uat01`.

_Domain hint: `Environment seed data / migrations for multi-tenant AI agent platform (UAT environment)`_

## Responsibility

Provides environment-specific seed data for the uat01 tenant environment, defining initial agent configurations (orchestrator, architect, developer, tester, devops) and tenant-level settings such as LLM cache options, MCP server endpoints, fallback behavior, agentic mode, and allowed AI models. This module is isolated in the dependency graph and is consumed by migration/bootstrapping tooling to populate the uat01 environment.

## At a glance

| Dimension | Value |
|---|---|
| Files | 5 |
| Public surface | 2 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `agents.json`
- `tenant_configs.json`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `migrations/seed_data/uat01/agents.json` | Provides seed data configuration for multiple specialized agents in the uat01 environment, includ… | — |
| `migrations/seed_data/uat01/tenant_configs.json` | Provides seed data for tenant configurations in the devops11 environment. Contains tenant-specifi… | — |
| `migrations/seed_data/uat01/tenant_configs.json` | Provides seed data for tenant configurations in the devops11 environment. Contains tenant-specifi… | — |
| `migrations/seed_data/uat01/tenant_configs.json` | Provides seed data for tenant configurations in the devops11 environment. Contains tenant-specifi… | — |
| `migrations/seed_data/uat01/tenant_configs.json` | Provides seed data for tenant configurations in the devops11 environment. Contains tenant-specifi… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/migrations__seed_data__uat01.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
