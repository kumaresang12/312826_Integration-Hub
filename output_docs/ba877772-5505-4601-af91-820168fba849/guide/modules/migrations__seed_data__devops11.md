# Module — `migrations/seed_data/devops11`

_Domain hint: `DevOps multi-agent platform seed/configuration data`_

## Responsibility

Provides static JSON seed data for the `devops11` environment/tenant, defining both the roster of DevOps agents (an orchestrator plus specialized code analyzer, deployment, and monitoring agents with their capabilities, API endpoints, and runtime parameters) and the tenant-level configuration (LiteLLM proxy settings, semantic LLM cache, MCP server URLs, and agent execution parameters). As an isolated seed module with no code dependencies, it is consumed by migration/bootstrap tooling to populate the database for the devops11 tenant.

## Public surface

- `agents.json`
- `tenant_configs.json`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `migrations/seed_data/devops11/agents.json` | Provides seed data configuration for multiple DevOps agents in the devops11 environment, includin… | — |
| `migrations/seed_data/devops11/tenant_configs.json` | Defines tenant configuration for the devops11 environment, specifying LiteLLM proxy settings, LLM… | — |

---

See also: [Modules index](index.md) — every module in this run.
