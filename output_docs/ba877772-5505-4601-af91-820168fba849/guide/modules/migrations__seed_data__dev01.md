# Module — `migrations/seed_data/dev01`

_Domain hint: `Multi-tenant AI agent platform provisioning / development environment seeding`_

## Responsibility

Provides development-environment (dev01) seed data as static JSON fixtures for database migrations. Contains initial agent definitions (orchestrator plus coding, research, and analysis agents with capabilities, endpoints, auth, and runtime parameters) and tenant configuration (LiteLLM proxy, semantic LLM caching with reranking, MCP server endpoints, and agent execution parameters). This module is isolated in the dependency graph — it exports no code and is consumed by migration/seeding tooling at deployment time to bootstrap a dev tenant.

## Public surface

- `agents.json`
- `tenant_configs.json`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `migrations/seed_data/dev01/agents.json` | Provides seed data for development environment (dev01) agent configurations. Defines multiple age… | — |
| `migrations/seed_data/dev01/tenant_configs.json` | This file provides seed data for tenant configuration in the dev01 environment. It specifies Lite… | — |

---

See also: [Modules index](index.md) — every module in this run.
