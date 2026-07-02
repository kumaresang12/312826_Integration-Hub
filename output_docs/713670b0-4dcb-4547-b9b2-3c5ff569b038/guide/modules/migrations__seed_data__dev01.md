# Module — `migrations/seed_data/dev01`

_Domain hint: `Database migrations / environment seed data for a multi-tenant agent orchestration platform`_

## Responsibility

Provides static JSON seed data for initializing the dev01 development environment database. Contains agent configurations (orchestrator and specialized agents with capabilities, endpoints, skills, and runtime settings) and tenant configurations (LiteLLM proxy settings, LLM cache with semantic reranking, MCP server URLs, and agent behavior parameters). This module is a leaf data artifact consumed by migration/seeding tooling rather than by other code modules.

## Public surface

- `agents.json`
- `tenant_configs.json`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `migrations/seed_data/dev01/agents.json` | Provides seed data for agent configurations in the dev01 environment. Defines multiple agents (or… | — |
| `migrations/seed_data/dev01/tenant_configs.json` | Provides tenant configuration seed data for the dev01 environment, defining LiteLLM proxy setting… | — |

---

See also: [Modules index](index.md) — every module in this run.
