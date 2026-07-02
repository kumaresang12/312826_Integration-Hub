# Module — `migrations/seed_data/dev01` (LLD)

The `migrations/seed_data/dev01` directory holds static JSON fixtures that bootstrap a complete development tenant at deployment time. With zero fan-in and zero fan-out, this is a true leaf module in the dependency graph—it exports no code and is consumed exclusively by migration or seeding tooling outside the runtime application. The two fixtures, `agents.json` and `tenant_configs.json`, encode orchestrator and specialist agent definitions (coding, research, analysis) alongside tenant-wide settings for LiteLLM proxy routing, semantic caching with reranking, and MCP server endpoints.

Because the module's public surface consists solely of JSON documents rather than executable symbols, developers will never import from this path in application code. Any changes to agent capabilities, authentication schemes, or runtime parameters require editing the seed files directly and re-running the migration pipeline. This isolation simplifies the review surface—no risk of coupling to business logic—but also means the fixtures can drift from the schema enforced by the models that consume them unless type-checked or validated during the migration step.

For the complete file listing and per-file purpose annotations, consult the **Codebase Guide** entry for `migrations/seed_data/dev01`.

_Domain hint: `Multi-tenant AI agent platform provisioning / development environment seeding`_

## Responsibility

Provides development-environment (dev01) seed data as static JSON fixtures for database migrations. Contains initial agent definitions (orchestrator plus coding, research, and analysis agents with capabilities, endpoints, auth, and runtime parameters) and tenant configuration (LiteLLM proxy, semantic LLM caching with reranking, MCP server endpoints, and agent execution parameters). This module is isolated in the dependency graph — it exports no code and is consumed by migration/seeding tooling at deployment time to bootstrap a dev tenant.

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
| `migrations/seed_data/dev01/agents.json` | Provides seed data for development environment (dev01) agent configurations. Defines multiple age… | — |
| `migrations/seed_data/dev01/tenant_configs.json` | This file provides seed data for tenant configuration in the dev01 environment. It specifies Lite… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/migrations__seed_data__dev01.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
