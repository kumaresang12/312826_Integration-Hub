# Module — `migrations/seed_data/uat01`

_Domain hint: `Environment-specific database seed data for multi-agent/multi-tenant platform provisioning (UAT01)`_

## Responsibility

Provides static JSON seed data for the UAT01 environment, defining agent configurations (an orchestrator plus specialized research, data analysis, creative, and technical agents with their capabilities, endpoints, and skills) and tenant configurations (LiteLLM proxy endpoints, LLM cache settings, MCP server URLs, and agent behavior parameters). These files are consumed by migration/seeding tooling to populate the database for the UAT01 environment.

## Public surface

- `agents.json`
- `tenant_configs.json`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `migrations/seed_data/uat01/agents.json` | Defines agent configurations for the UAT01 environment, including an orchestrator agent and multi… | — |
| `migrations/seed_data/uat01/tenant_configs.json` | Provides tenant configuration data for the uat01 environment, defining LiteLLM proxy endpoints, L… | — |

---

See also: [Modules index](index.md) — every module in this run.
