# Module — `migrations/seed_data/devops11` (LLD)

The `migrations/seed_data/devops11` directory holds JSON seed data for bootstrapping the devops11 environment database with agent and tenant configurations. With zero fan-in and zero fan-out, this module sits entirely outside the runtime dependency graph—no code imports it, and it imports nothing. The two files constituting its public surface, `agents.json` and `tenant_configs.json`, define agent capabilities, skills, runtime settings, protocols, LiteLLM proxy configuration, MCP server integration, model permissions, and agentic mode toggles for the multi-tenant AI platform.

Because this module has no collaborators and no dependent modules, it functions strictly as static bootstrap data consumed by migration scripts during database initialization. The isolation ensures that changes to agent or tenant seed profiles remain decoupled from application logic, though it also means any schema evolution in the consuming migration code must be manually synchronized with the JSON structure here. This lack of programmatic enforcement is typical for seed-data modules but warrants caution during refactoring.

For the complete file inventory and per-file purposes within this module, consult the **Codebase Guide** entry for `migrations/seed_data/devops11`.

_Domain hint: `Database migration / seed data for multi-tenant AI agent platform (DevOps environment)`_

## Responsibility

Provides JSON seed data files for initializing the devops11 environment database, including agent configurations (capabilities, skills, runtime settings, protocols) and tenant configurations (LiteLLM proxy settings, MCP server integration, model permissions, agentic mode settings). This module is isolated with no code dependencies and serves purely as static bootstrap data consumed by migration scripts.

## At a glance

| Dimension | Value |
|---|---|
| Files | 2 |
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
| `migrations/seed_data/devops11/agents.json` | Defines seed data for multiple AI agents in the devops11 environment. Contains configuration reco… | `agent_id`, `agent_name`, `display_name`, … (+10) |
| `migrations/seed_data/devops11/tenant_configs.json` | Provides seed data for tenant configurations in the devops11 environment, defining settings such… | `tenant_id`, `tenant_name`, `litellm_proxy_url`, … (+12) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/migrations__seed_data__devops11.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
