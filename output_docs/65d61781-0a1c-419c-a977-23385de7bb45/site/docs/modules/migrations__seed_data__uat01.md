# Module — `migrations/seed_data/uat01`

_Domain hint: `Multi-tenant AI agent platform provisioning / environment seeding (UAT)`_

## Responsibility

Provides seed data for the UAT01 tenant environment, defining the initial agent roster (orchestrator plus specialized SAP, Salesforce, and ServiceNow agents with their capabilities, endpoints, auth, and metadata) and tenant-level configuration (LiteLLM proxy, LLM cache, MCP server URLs, agent behavior settings). Consumed by migration/seeding tooling to bootstrap the UAT01 tenant; this module is isolated in the code graph and holds only static JSON configuration.

## Public surface

- `agents.json`
- `tenant_configs.json`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `migrations/seed_data/uat01/agents.json` | Provides seed data for agent configurations in the uat01 environment. Defines various agent types… | — |
| `migrations/seed_data/uat01/tenant_configs.json` | Provides seed data configuration for the uat01 tenant environment, specifying LiteLLM proxy setti… | — |
| `migrations/seed_data/uat01/tenant_configs.json` | Provides seed data configuration for the uat01 tenant environment, specifying LiteLLM proxy setti… | — |
| `migrations/seed_data/uat01/tenant_configs.json` | Provides seed data configuration for the uat01 tenant environment, specifying LiteLLM proxy setti… | — |
| `migrations/seed_data/uat01/tenant_configs.json` | Provides seed data configuration for the uat01 tenant environment, specifying LiteLLM proxy setti… | — |

---

See also: [Modules index](index.md) — every module in this run.
