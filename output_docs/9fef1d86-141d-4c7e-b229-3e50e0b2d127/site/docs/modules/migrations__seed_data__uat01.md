# Module — `migrations/seed_data/uat01`

_Domain hint: `Environment seeding / multi-tenant agent platform configuration (UAT deployment)`_

## Responsibility

Provides environment-specific seed data (JSON fixtures) for the `uat01` deployment, defining initial agent registrations (orchestrator, architect, developer, tester, devops) with their capabilities, endpoints, runtime parameters, and credentials, along with tenant configuration defaults such as LLM cache settings, MCP server endpoints, fallback agent behavior, agentic mode, and allowed AI models. This module is a data-only artifact consumed by migration/seeding tooling to bootstrap the uat01 environment.

## Public surface

- `agents.json`
- `tenant_configs.json`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `migrations/seed_data/uat01/agents.json` | Provides seed data configuration for multiple specialized agents in the uat01 environment, includ… | — |
| `migrations/seed_data/uat01/tenant_configs.json` | Provides seed data for tenant configurations in the devops11 environment. Contains tenant-specifi… | — |

---

See also: [Modules index](index.md) — every module in this run.
