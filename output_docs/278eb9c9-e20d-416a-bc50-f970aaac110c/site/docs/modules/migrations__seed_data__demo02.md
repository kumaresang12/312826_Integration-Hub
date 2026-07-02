# Module — `migrations/seed_data/demo02`

_Domain hint: `Database seed/fixture data for a multi-tenant AI agent orchestration platform (demo02 environment)`_

## Responsibility

Contains static JSON seed data for the demo02 environment, providing initial database fixtures for agent registrations (`agents.json`) and tenant configurations (`tenant_configs.json`). The agent seeds define multiple agents such as Polymorphic Agent and Blueprint Architect with their capabilities, skills, and runtime settings, while tenant configs seed LiteLLM proxy settings, LLM cache, MCP server integration, fallback/secondary agent behavior, tool approval rules, and allowed models. This module is isolated with no code-level dependencies and is consumed externally by migration or bootstrap scripts that load these fixtures into the database.

## Public surface

- `agents.json`
- `tenant_configs.json`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `migrations/seed_data/demo02/agents.json` | Provides seed data for agent configurations in the demo02 environment. Contains JSON definitions… | `agent_id`, `agent_name`, `display_name`, … (+19) |
| `migrations/seed_data/demo02/tenant_configs.json` | Provides seed data for tenant configurations in the demo02 environment, defining settings such as… | `tenant_id`, `tenant_name`, `litellm_proxy_url`, … (+12) |

---

See also: [Modules index](index.md) — every module in this run.
