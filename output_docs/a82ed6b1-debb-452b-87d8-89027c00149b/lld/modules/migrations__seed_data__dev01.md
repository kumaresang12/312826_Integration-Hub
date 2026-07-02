# Module — `migrations/seed_data/dev01` (LLD)

The `migrations/seed_data/dev01` directory holds JSON fixtures for bootstrapping the `dev01` tenant in development environments. Its responsibility is narrow: supply static data records that migration or seeding tooling consumes to populate agent registrations and tenant-scoped configuration. The module exposes `agents.json` (agent metadata, capabilities, skills, runtime settings, protocol versions) and `tenant_configs.json` (LiteLLM proxy URLs, LLM caching with reranking, MCP server endpoints and allowed tools, fallback agent behavior, agentic mode limits, allowed models) as its public surface. Both files are pure data with no executable logic.

The substrate confirms zero fan-in and zero fan-out—this is a leaf module in the strictest sense, consumed only by external bootstrap scripts that lie outside the tracked dependency graph. No other modules import from `migrations/seed_data/dev01`, and it declares no collaborators. This isolation is intentional: seed data should remain inert until explicitly invoked by tooling, preventing accidental runtime coupling to application layers. The lack of dependent modules also means changes to fixture schemas or values will not ripple through the codebase, though they may silently break bootstrap scripts if those scripts assume a particular JSON shape.

For the complete file inventory and per-file purpose annotations, consult the **Codebase Guide** entry for `migrations/seed_data/dev01`.

_Domain hint: `Multi-tenant AI agent platform bootstrap / database seeding for development environments`_

## Responsibility

Provides development-environment seed data (JSON fixtures) for the `dev01` tenant, supplying initial database records for agent registrations and tenant-level configuration. The `agents.json` file defines agent entities with their metadata, capabilities, skills, runtime settings, and protocol versions, while `tenant_configs.json` specifies tenant-scoped settings including LiteLLM proxy configuration, LLM caching with reranking, MCP server URLs and allowed tools, fallback/secondary agent behavior, agentic mode limits, and allowed models. This module is isolated in the dependency graph — it is pure static data consumed by migration/bootstrap tooling to initialize a dev environment.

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
| `migrations/seed_data/dev01/agents.json` | Provides seed data for agent entities in the dev01 environment, defining agent configurations inc… | `agent_id`, `agent_name`, `display_name`, … (+19) |
| `migrations/seed_data/dev01/tenant_configs.json` | This file provides seed data configuration for a dev01 tenant environment, specifying LiteLLM pro… | `tenant_id`, `tenant_name`, `litellm_proxy_url`, … (+12) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/migrations__seed_data__dev01.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
