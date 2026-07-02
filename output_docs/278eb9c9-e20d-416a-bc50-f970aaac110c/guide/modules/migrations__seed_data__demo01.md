# Module — `migrations/seed_data/demo01`

_Domain hint: `Demo tenant seeding / initial configuration for a multi-tenant agentic AI platform`_

## Responsibility

Provides static JSON seed data for the demo01 environment, defining initial agent definitions (`orchestrator-001` polymorphic-agent and `architect-002` blueprint-architect) and tenant-level configuration including LiteLLM proxy settings, LLM cache, MCP server URLs, fallback/secondary agent behavior, agentic mode limits, and allowed AI models. This module is isolated in the dependency graph and is intended to be loaded by migration/seeding tooling to bootstrap a demo tenant.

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

See also: [Modules index](index.md) — every module in this run.
