# Module — `migrations/seed_data/demo01`

_Domain hint: `Database migration seed data for multi-tenant AI agent platform (demo environment)`_

## Responsibility

Contains static seed data (JSON) for the `demo01` demo environment, used by database migrations to populate initial rows for agents and tenant configuration. `agents.json` defines a roster of agents (orchestrator, architect, and specialized agents) with their endpoints, capabilities, provider details, and runtime configuration for the `ih_agents` table, while `tenant_configs.json` supplies tenant-scoped settings for LiteLLM proxy integration, LLM caching, MCP server endpoints, and agent operational parameters. The module is isolated in the dependency graph — it exposes no code, only data assets consumed by migration tooling elsewhere.

## Public surface

- `agents.json`
- `tenant_configs.json`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `migrations/seed_data/demo01/agents.json` | Provides seed data for the demo01 environment, defining a collection of agent configurations incl… | `Agent records for ih_agents table` |
| `migrations/seed_data/demo01/tenant_configs.json` | Provides tenant configuration data for the demo01 environment. Defines settings for LiteLLM proxy… | — |

---

See also: [Modules index](index.md) — every module in this run.
