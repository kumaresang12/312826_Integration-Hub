# Module — `migrations/seed_data/uat01`

_Domain hint: `Multi-tenant AI agent platform seed data / environment provisioning`_

## Responsibility

Provides static JSON seed data for bootstrapping the `uat01` (user acceptance testing) environment. Contains initial agent registrations (e.g. Polymorphic Agent, Blueprint Architect) with their capabilities, skills, runtime settings, and A2A protocol metadata, along with tenant configuration data covering LiteLLM proxy setup, LLM caching, MCP server integration, agent behavior toggles, and allowed model lists. This module is isolated in the dependency graph and is consumed externally by migration/seeding tooling rather than by other code modules.

## Public surface

- `agents.json`
- `tenant_configs.json`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `migrations/seed_data/uat01/agents.json` | This JSON file provides seed data for initializing agent configurations in the uat01 environment.… | `agent_id`, `agent_name`, `display_name`, … (+19) |
| `migrations/seed_data/uat01/tenant_configs.json` | This JSON file serves as seed data for tenant configurations in the uat01 environment. It defines… | `tenant_id`, `tenant_name`, `litellm_proxy_url`, … (+12) |

---

See also: [Modules index](index.md) — every module in this run.
