# Module — `migrations/seed_data/uat01`

_Domain hint: `Database migration / environment seed data for a multi-tenant AI agent platform`_

## Responsibility

Provides environment-specific seed data (JSON fixtures) for the UAT01 deployment, used by database migrations to bootstrap tenant configurations and agent registrations. Contains `agents.json` defining agent metadata, capabilities, runtime settings, and status, alongside `tenant_configs.json` specifying tenant-level LiteLLM proxy settings, caching, MCP integration, agent orchestration flags, and allowed models. This module is isolated (no code dependencies) and serves as static input data consumed by migration scripts.

## Public surface

- `agents.json`
- `tenant_configs.json`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `migrations/seed_data/uat01/agents.json` | Provides seed data for UAT01 environment agents, defining agent configurations including metadata… | `agent_id`, `agent_name`, `display_name`, … (+19) |
| `migrations/seed_data/uat01/tenant_configs.json` | Provides tenant configuration data for the demo02 environment, specifying LiteLLM proxy settings,… | `tenant_id`, `tenant_name`, `litellm_proxy_url`, … (+12) |
| `migrations/seed_data/uat01/tenant_configs.json` | Provides tenant configuration data for the demo02 environment, specifying LiteLLM proxy settings,… | `tenant_id`, `tenant_name`, `litellm_proxy_url`, … (+12) |
| `migrations/seed_data/uat01/tenant_configs.json` | Provides tenant configuration data for the demo02 environment, specifying LiteLLM proxy settings,… | `tenant_id`, `tenant_name`, `litellm_proxy_url`, … (+12) |
| `migrations/seed_data/uat01/tenant_configs.json` | Provides tenant configuration data for the demo02 environment, specifying LiteLLM proxy settings,… | `tenant_id`, `tenant_name`, `litellm_proxy_url`, … (+12) |

---

See also: [Modules index](index.md) — every module in this run.
