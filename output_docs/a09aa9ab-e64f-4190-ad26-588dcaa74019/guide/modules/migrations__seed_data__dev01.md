# Module — `migrations/seed_data/dev01`

_Domain hint: `Development environment seeding / configuration bootstrap for a multi-tenant agent orchestration platform`_

## Responsibility

Contains static JSON seed data for the dev01 development environment, providing initial configurations for agents (orchestrator and specialized agents with capabilities, endpoints, and auth settings) and tenant configurations (LiteLLM proxy, LLM caching, MCP server endpoints, and agent behavior parameters for 'Integration Hub Tenant 1'). This module is isolated with no code dependencies; it is consumed by migration/seeding tooling at deployment time to bootstrap the dev01 environment.

## Public surface

- `agents.json`
- `tenant_configs.json`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `migrations/seed_data/dev01/agents.json` | Provides seed data configuration for development agents in the dev01 environment, including orche… | — |
| `migrations/seed_data/dev01/tenant_configs.json` | Provides seed data for tenant configuration in the dev01 environment, specifically for 'Integrati… | — |

---

See also: [Modules index](index.md) — every module in this run.
