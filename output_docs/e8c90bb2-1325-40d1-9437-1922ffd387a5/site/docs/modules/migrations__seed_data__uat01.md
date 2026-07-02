# Module — `migrations/seed_data/uat01`

_Domain hint: `Environment bootstrapping / seed data for a multi-tenant agentic AI platform (UAT environment)`_

## Responsibility

Provides static JSON seed data for the uat01 environment, defining initial agent registrations (orchestrator, architect, developer, tester, devops) and tenant-specific configuration for the `ihtenant1` tenant (LLM cache settings, MCP server URLs, fallback agents, agentic mode, allowed models). This module is a data-only, isolated resource with no code dependencies, consumed by migration or bootstrap tooling to populate the uat01 environment.

## Public surface

- `agents.json`
- `tenant_configs.json`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `migrations/seed_data/uat01/agents.json` | Provides seed data configuration for multiple specialized agents in the uat01 environment, includ… | — |
| `migrations/seed_data/uat01/tenant_configs.json` | Provides seed configuration data for the 'ihtenant1' tenant in the uat01 environment, including L… | — |

---

See also: [Modules index](index.md) — every module in this run.
