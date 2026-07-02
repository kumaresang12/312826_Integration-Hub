# Module — `migrations/seed_data/uat01` (LLD)

The `migrations/seed_data/uat01` directory is a pure data module with zero fan-in and zero fan-out, holding static JSON configuration that bootstraps the UAT01 tenant environment. It defines an orchestrator agent plus specialized agents for SAP, Salesforce, and ServiceNow—each with capabilities, endpoints, and authentication metadata—alongside tenant-level settings for LiteLLM proxy, LLM cache, MCP server URLs, and agent behavior tuning. This isolation is deliberate: the module serves as an immutable snapshot consumed by migration or seeding tooling at provisioning time, never imported by runtime application code.

The public surface exposes `agents.json` and `tenant_configs.json` as the two declarative contracts. Because no other modules depend on `migrations/seed_data/uat01` and it depends on none, the data remains decoupled from business logic, ensuring that changes to agent rosters or tenant parameters stay confined to version-controlled JSON edits without propagating through the codebase. The absence of collaborators underscores that this is a leaf module in the dependency graph, albeit one that feeds infrastructure rather than runtime execution.

For a complete file listing and per-file purposes within `migrations/seed_data/uat01`, consult the Codebase Guide entry for this module.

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
| `migrations/seed_data/uat01/agents.json` | Provides seed data configuration for agents in the UAT01 environment, defining an orchestrator ag… | — |
| `migrations/seed_data/uat01/tenant_configs.json` | Defines tenant configuration for a demo02 environment, likely specifying LiteLLM proxy settings,… | — |
| `migrations/seed_data/uat01/tenant_configs.json` | Defines tenant configuration for a demo02 environment, likely specifying LiteLLM proxy settings,… | — |
| `migrations/seed_data/uat01/tenant_configs.json` | Defines tenant configuration for a demo02 environment, likely specifying LiteLLM proxy settings,… | — |
| `migrations/seed_data/uat01/tenant_configs.json` | Defines tenant configuration for a demo02 environment, likely specifying LiteLLM proxy settings,… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/migrations__seed_data__uat01.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
