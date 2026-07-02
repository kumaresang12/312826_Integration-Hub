# Module — `migrations/seed_data/dev01`

_Domain hint: `Multi-tenant AI agent platform bootstrap / database seeding for development environments`_

## Responsibility

Provides development-environment seed data (JSON fixtures) for the `dev01` tenant, supplying initial database records for agent registrations and tenant-level configuration. The `agents.json` file defines agent entities with their metadata, capabilities, skills, runtime settings, and protocol versions, while `tenant_configs.json` specifies tenant-scoped settings including LiteLLM proxy configuration, LLM caching with reranking, MCP server URLs and allowed tools, fallback/secondary agent behavior, agentic mode limits, and allowed models. This module is isolated in the dependency graph — it is pure static data consumed by migration/bootstrap tooling to initialize a dev environment.

## Public surface

- `agents.json`
- `tenant_configs.json`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `migrations/seed_data/dev01/agents.json` | Provides seed data for agent entities in the dev01 environment, defining agent configurations inc… | `agent_id`, `agent_name`, `display_name`, … (+19) |
| `migrations/seed_data/dev01/tenant_configs.json` | This file provides seed data configuration for a dev01 tenant environment, specifying LiteLLM pro… | `tenant_id`, `tenant_name`, `litellm_proxy_url`, … (+12) |

---

See also: [Modules index](index.md) — every module in this run.
