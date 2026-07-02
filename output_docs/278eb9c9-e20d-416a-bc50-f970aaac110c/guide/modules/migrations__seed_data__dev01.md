# Module — `migrations/seed_data/dev01`

_Domain hint: `Development environment seeding for a multi-tenant AI agent platform`_

## Responsibility

Provides JSON seed data for initializing the dev01 environment database, containing predefined agent configurations (e.g., Polymorphic Agent, Blueprint Architect) with their skills, protocols, and runtime settings, as well as tenant configuration records including LiteLLM proxy setup, LLM cache config, MCP server URLs, agentic mode settings, and model permissions. This module is isolated with no code dependencies and serves as static fixture data consumed by migration or bootstrap tooling.

## Public surface

- `agents.json`
- `tenant_configs.json`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `migrations/seed_data/dev01/agents.json` | This file provides seed data for multiple agent configurations in the dev01 environment. It defin… | `agent_id`, `agent_name`, `display_name`, … (+19) |
| `migrations/seed_data/dev01/tenant_configs.json` | Provides seed data configuration for tenant settings in the dev01 environment. Defines tenant-spe… | `tenant_id`, `tenant_name`, `litellm_proxy_url`, … (+12) |

---

See also: [Modules index](index.md) — every module in this run.
