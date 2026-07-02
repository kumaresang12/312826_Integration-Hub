# Module — `migrations/seed_data/demo02`

_Domain hint: `Database seeding / environment bootstrap for a multi-tenant agent platform`_

## Responsibility

Provides static JSON seed data for the 'demo02' demonstration environment, supplying initial agent definitions (capabilities, API endpoints, runtime parameters, credentials) via `agents.json` and tenant-level configuration (LLM cache settings, MCP server URLs, fallback agent, agentic mode, allowed models) via `tenant_configs.json`. This module is an isolated data-only asset consumed by migration/bootstrap tooling to initialize the demo02 environment.

## Public surface

- `agents.json`
- `tenant_configs.json`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `migrations/seed_data/demo02/agents.json` | Provides seed data configuration for multiple specialized agents in the demo02 environment, defin… | — |
| `migrations/seed_data/demo02/tenant_configs.json` | Defines tenant configuration data for the demo02 environment, specifying LLM cache settings, MCP… | — |

---

See also: [Modules index](index.md) — every module in this run.
