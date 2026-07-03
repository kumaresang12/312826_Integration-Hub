# Module — `migrations/seed_data/uat01`

_Domain hint: `Environment seed data / migrations for multi-tenant AI agent platform (UAT environment)`_

## Responsibility

Provides environment-specific seed data for the uat01 tenant environment, defining initial agent configurations (orchestrator, architect, developer, tester, devops) and tenant-level settings such as LLM cache options, MCP server endpoints, fallback behavior, agentic mode, and allowed AI models. This module is isolated in the dependency graph and is consumed by migration/bootstrapping tooling to populate the uat01 environment.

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

See also: [Modules index](index.md) — every module in this run.
