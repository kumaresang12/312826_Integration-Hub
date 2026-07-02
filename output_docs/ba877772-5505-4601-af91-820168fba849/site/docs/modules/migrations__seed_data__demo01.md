# Module — `migrations/seed_data/demo01`

_Domain hint: `Database seeding / demo environment provisioning for a multi-tenant AI agent platform`_

## Responsibility

Provides static seed data (JSON files) for the demo01 tenant environment, containing initial agent configurations and tenant-level settings such as LiteLLM proxy settings, semantic LLM cache, MCP server URLs, and agent execution parameters. This module is consumed by database migration or seeding scripts to populate a demo/testing environment with a functional baseline configuration.

## Public surface

- `agents.json`
- `tenant_configs.json`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `migrations/seed_data/demo01/agents.json` | Provides seed data defining agent configurations for the demo01 environment, including agent capa… | `Agent configuration records` |
| `migrations/seed_data/demo01/tenant_configs.json` | Defines tenant configuration for demo01 environment, including LiteLLM proxy settings, LLM cache… | — |

---

See also: [Modules index](index.md) — every module in this run.
