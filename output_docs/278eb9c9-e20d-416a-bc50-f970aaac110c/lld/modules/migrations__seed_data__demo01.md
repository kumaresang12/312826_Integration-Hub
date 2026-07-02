# Module — `migrations/seed_data/demo01` (LLD)

The `migrations/seed_data/demo01` module sits at zero fan-in and zero fan-out, establishing it as a pure data artifact with no programmatic dependents or dependencies. It holds two JSON files—`agents.json` and `tenant_configs.json`—that define the initial state for a demonstration tenant in a multi-tenant agentic AI platform. The public surface exposes seventeen configuration keys, including agent identifiers (`orchestrator-001`, `architect-002`), infrastructure endpoints (`litellm_proxy_url`, `mcp_server_urls`), and behavioral toggles (`enable_fallback_agent`, `enable_secondary_agents`), all intended for consumption by external migration or seeding tooling rather than runtime module imports.

Because this module has no collaborators, it cannot trigger side effects or couple to evolving business logic; changes here remain scoped to the seed data contract. The isolation also means discovery relies entirely on out-of-band knowledge—developers unfamiliar with the migration workflow may overlook these files when adjusting tenant configuration schemas elsewhere in the codebase. The two-file structure implies a separation between agent definitions and tenant-level operational settings, though both share the `demo01` namespace and would typically be applied atomically during environment bootstraps.

For the complete file manifest and any additional notes on schema evolution, consult the **Codebase Guide** entry for `migrations/seed_data/demo01`.

_Domain hint: `Demo tenant seeding / initial configuration for a multi-tenant agentic AI platform`_

## Responsibility

Provides static JSON seed data for the demo01 environment, defining initial agent definitions (`orchestrator-001` polymorphic-agent and `architect-002` blueprint-architect) and tenant-level configuration including LiteLLM proxy settings, LLM cache, MCP server URLs, fallback/secondary agent behavior, agentic mode limits, and allowed AI models. This module is isolated in the dependency graph and is intended to be loaded by migration/seeding tooling to bootstrap a demo tenant.

## At a glance

| Dimension | Value |
|---|---|
| Files | 2 |
| Public surface | 17 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `agents.json`
- `tenant_configs.json`
- `orchestrator-001`
- `architect-002`
- `tenant_id`
- `litellm_proxy_url`
- `llm_cache_config`
- `mcp_server_urls`
- `mcp_allowed_tools`
- `enable_fallback_agent`
- `fallback_agent_id`
- `enable_secondary_agents`
- `max_secondary_agents`
- `agentic_mode_enabled`
- `max_agentic_iterations`
- `tools_requiring_approval`
- `allowed_models`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `migrations/seed_data/demo01/agents.json` | Provides seed data configuration for demo agents in the demo01 environment, defining two agents:… | `orchestrator-001`, `architect-002` |
| `migrations/seed_data/demo01/tenant_configs.json` | Provides seed data for tenant configuration in the demo01 environment. Defines settings such as L… | `tenant_id`, `tenant_name`, `litellm_proxy_url`, … (+12) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/migrations__seed_data__demo01.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
