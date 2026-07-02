# Module — `migrations/seed_data/demo01` (LLD)

The `migrations/seed_data/demo01` directory holds static JSON fixture files that seed the `demo01` environment's database tables during migration runs. Its public surface consists of `agents.json` and `tenant_configs.json`, which define a multi-agent roster (orchestrator, architect, specialized workers) and tenant-scoped configuration (LiteLLM proxy, caching, MCP endpoints) respectively. This module carries zero fan-in and zero fan-out, reflecting its role as a pure data dependency consumed by migration tooling that lives elsewhere in the codebase—no code is exported, and no other module is imported.

Because the module exposes only static assets, it introduces no coupling risk and requires no public surface contract beyond JSON schema stability. Migration scripts that reference these files sit outside this module's boundary, making `demo01` a leaf in the logical dependency graph even though it feeds the database layer. Engineers modifying agent configurations or tenant settings for the demo environment will touch these two files exclusively, with no cascading code changes required downstream.

For a complete file listing and per-file purpose statements, consult the Codebase Guide entry for `migrations/seed_data/demo01`.

_Domain hint: `Database migration seed data for multi-tenant AI agent platform (demo environment)`_

## Responsibility

Contains static seed data (JSON) for the `demo01` demo environment, used by database migrations to populate initial rows for agents and tenant configuration. `agents.json` defines a roster of agents (orchestrator, architect, and specialized agents) with their endpoints, capabilities, provider details, and runtime configuration for the `ih_agents` table, while `tenant_configs.json` supplies tenant-scoped settings for LiteLLM proxy integration, LLM caching, MCP server endpoints, and agent operational parameters. The module is isolated in the dependency graph — it exposes no code, only data assets consumed by migration tooling elsewhere.

## At a glance

| Dimension | Value |
|---|---|
| Files | 2 |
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
| `migrations/seed_data/demo01/agents.json` | Provides seed data for the demo01 environment, defining a collection of agent configurations incl… | `Agent records for ih_agents table` |
| `migrations/seed_data/demo01/tenant_configs.json` | Provides tenant configuration data for the demo01 environment. Defines settings for LiteLLM proxy… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/migrations__seed_data__demo01.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
