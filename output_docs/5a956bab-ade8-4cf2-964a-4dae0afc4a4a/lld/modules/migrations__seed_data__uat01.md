# Module — `migrations/seed_data/uat01` (LLD)

The `migrations/seed_data/uat01` directory is a leaf module with zero fan-in and zero fan-out, holding static JSON configurations that bootstrap the UAT01 tenant environment. Its public surface consists of `agents.json` and `tenant_configs.json`, which together define the initial agent roster—including an orchestrator and specialized agents for SAP, Salesforce, and ServiceNow—alongside tenant-level settings for LiteLLM proxy URLs, LLM caching, MCP server endpoints, and agent behavior parameters. Because no other module in the codebase imports from this directory, the data flows strictly outward: external migration or seeding tooling reads these files at deployment time, then writes them into the database or runtime configuration store.

This isolation is intentional. The module carries no executable logic and exports no symbols that other code can couple to, so changes to the seed data—adding agents, adjusting endpoints, toggling feature flags—remain confined to this directory. The trade-off is that the consumer of these JSON files lives outside the analyzed codebase, meaning the dependency is implicit rather than enforced by the module graph. If the migration tooling expects a different schema or additional fields, nothing in the static analysis will flag the mismatch until runtime.

For the complete file inventory and per-file purpose statements, consult the **Codebase Guide** entry for `migrations/seed_data/uat01`.

_Domain hint: `Multi-tenant AI agent platform provisioning / environment seeding (UAT)`_

## Responsibility

Provides seed data for the UAT01 tenant environment, defining the initial agent roster (orchestrator plus specialized SAP, Salesforce, and ServiceNow agents with their capabilities, endpoints, auth, and metadata) and tenant-level configuration (LiteLLM proxy, LLM cache, MCP server URLs, agent behavior settings). Consumed by migration/seeding tooling to bootstrap the UAT01 tenant; this module is isolated in the code graph and holds only static JSON configuration.

## At a glance

| Dimension | Value |
|---|---|
| Files | 5 |
| Public surface | 2 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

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

**Related surfaces.** [Codebase Guide entry](../../guide/modules/migrations__seed_data__uat01.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
