# Module — `migrations/seed_data/demo02`

_Domain hint: `Database migration seed data for multi-tenant AI agent platform (demo environment)`_

## Responsibility

Provides seed data files for the demo02 demonstration environment used during database migrations. Contains JSON fixtures defining tenant infrastructure configuration (LiteLLM proxy, semantic LLM caching, MCP server URLs, agent execution parameters) and a set of agents (orchestrator plus specialized agents with capabilities, API endpoints, and runtime settings) to bootstrap a working demo tenant. This module is isolated in the dependency graph and is consumed at migration time rather than by direct code imports.

## Public surface

- `agents.json`
- `tenant_configs.json`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `migrations/seed_data/demo02/agents.json` | Provides seed data for initializing agent configurations in the demo02 demonstration environment.… | — |
| `migrations/seed_data/demo02/tenant_configs.json` | Defines tenant configuration for the demo02 environment, specifying LiteLLM proxy settings, LLM c… | — |

---

See also: [Modules index](index.md) — every module in this run.
