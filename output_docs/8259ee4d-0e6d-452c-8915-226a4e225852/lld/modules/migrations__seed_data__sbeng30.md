# Module — `migrations/seed_data/sbeng30` (LLD)

The `migrations/seed_data/sbeng30` directory holds environment-specific seed data for the sbeng30 migration target, comprising JSON files that define baseline agent and tenant configurations loaded by the migration tooling at deployment time. With zero fan-in and fan-out, this module is a pure data artifact—no code dependencies or collaborators reference it, and it references none in return. The public surface exposes `agents.json` and `tenant_configs.json`, which external migration runners consume to hydrate the database with agent metadata (Blueprint Architect, Value Analyst capabilities and runtime settings) and tenant-level configuration (LLM cache toggles, MCP server endpoints, agentic mode flags, allowed model lists).

This isolation is typical of seed data modules: they live outside the runtime dependency graph, serving only as inert payloads for deployment pipelines. The absence of dependent modules confirms that application code never imports these files directly—they exist solely for the migration layer. The fourteen files in the directory suggest either multiple environment variants or historical snapshots, though the public surface names only two; readers should verify whether the additional files represent staging data, rollback points, or test fixtures to avoid confusion during schema changes.

For the complete file manifest and per-file purposes, consult the Codebase Guide entry for `migrations/seed_data/sbeng30`, which enumerates all fourteen files and clarifies the role of non-public artifacts in the directory.

_Domain hint: `Database migrations / seed data for multi-tenant AI agent platform`_

## Responsibility

Provides seed data files for the sbeng30 migration environment, supplying initial database records for AI agent configurations (agent metadata, capabilities, runtime settings, and skills for agents like Blueprint Architect and Value Analyst) and tenant configurations (LLM cache options, MCP server endpoints, fallback agent behavior, agentic mode settings, and allowed AI models). This module is isolated with no code-level dependencies, consumed by migration tooling that loads the JSON into target environments.

## At a glance

| Dimension | Value |
|---|---|
| Files | 14 |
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
| `migrations/seed_data/sbeng30/agents.json` | Provides seed data for AI agent configurations in the sbeng10 environment, defining agent metadat… | — |
| `migrations/seed_data/sbeng30/agents.json` | Provides seed data for AI agent configurations in the sbeng10 environment, defining agent metadat… | — |
| `migrations/seed_data/sbeng30/agents.json` | Provides seed data for AI agent configurations in the sbeng10 environment, defining agent metadat… | — |
| `migrations/seed_data/sbeng30/agents.json` | Provides seed data for AI agent configurations in the sbeng10 environment, defining agent metadat… | — |
| `migrations/seed_data/sbeng30/agents.json` | Provides seed data for AI agent configurations in the sbeng10 environment, defining agent metadat… | — |
| `migrations/seed_data/sbeng30/tenant_configs.json` | Provides seed data for tenant configurations in the devops11 environment. Contains tenant-specifi… | — |
| `migrations/seed_data/sbeng30/tenant_configs.json` | Provides seed data for tenant configurations in the devops11 environment. Contains tenant-specifi… | — |
| `migrations/seed_data/sbeng30/tenant_configs.json` | Provides seed data for tenant configurations in the devops11 environment. Contains tenant-specifi… | — |
| `migrations/seed_data/sbeng30/tenant_configs.json` | Provides seed data for tenant configurations in the devops11 environment. Contains tenant-specifi… | — |
| `migrations/seed_data/sbeng30/tenant_configs.json` | Provides seed data for tenant configurations in the devops11 environment. Contains tenant-specifi… | — |
| `migrations/seed_data/sbeng30/tenant_configs.json` | Provides seed data for tenant configurations in the devops11 environment. Contains tenant-specifi… | — |
| `migrations/seed_data/sbeng30/tenant_configs.json` | Provides seed data for tenant configurations in the devops11 environment. Contains tenant-specifi… | — |
| `migrations/seed_data/sbeng30/tenant_configs.json` | Provides seed data for tenant configurations in the devops11 environment. Contains tenant-specifi… | — |
| `migrations/seed_data/sbeng30/tenant_configs.json` | Provides seed data for tenant configurations in the devops11 environment. Contains tenant-specifi… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/migrations__seed_data__sbeng30.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
