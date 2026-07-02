# Module — `migrations/seed_data/devops11`

_Domain hint: `DevOps tenant provisioning / agent orchestration seed data`_

## Responsibility

Provides static JSON seed data for the `devops11` tenant environment, supplying initial agent definitions (an orchestrator plus specialized agents with capabilities, endpoints, skills, and runtime settings) and tenant configuration (LiteLLM proxy settings, LLM cache, MCP server endpoints, agent behavior parameters). This module is isolated in the dependency graph and is consumed by database migration/seeding processes rather than imported as code.

## Public surface

- `agents.json`
- `tenant_configs.json`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `migrations/seed_data/devops11/agents.json` | Provides seed data defining agent configurations for the devops11 environment, including an orche… | — |
| `migrations/seed_data/devops11/tenant_configs.json` | Provides tenant configuration data for the devops11 environment, defining LiteLLM proxy settings,… | — |

---

See also: [Modules index](index.md) — every module in this run.
