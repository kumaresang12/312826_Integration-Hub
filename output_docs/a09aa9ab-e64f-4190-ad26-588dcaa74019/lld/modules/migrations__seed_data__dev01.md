# Module — `migrations/seed_data/dev01` (LLD)

The `migrations/seed_data/dev01` module holds static JSON fixtures that bootstrap a development environment for a multi-tenant agent orchestration platform. Its public surface consists of two data files—`agents.json` and `tenant_configs.json`—which define orchestrator and specialized agent configurations (capabilities, endpoints, auth settings) plus tenant-level parameters (LiteLLM proxy, LLM caching, MCP server endpoints, agent behavior knobs) for a tenant named "Integration Hub Tenant 1." With zero fan-in and zero fan-out, this is a leaf module in the strictest sense: no other module in the codebase imports it, and it imports nothing in return. The isolation is intentional; migration or seeding tooling consumes these JSON files at deployment time via file-system reads rather than code-level dependencies, keeping seed data decoupled from application logic.

Because the module has no collaborators, reviewers will not find conventional import statements or class references to trace. Instead, the coupling occurs at the infrastructure layer—scripts or migration runners that discover `dev01/*.json` by path convention. This design keeps environment-specific fixtures easy to version and swap but means the module's usage is invisible to static dependency analysis. For a comprehensive list of the two JSON files and their schema details, refer to the **Codebase Guide** entry for `migrations/seed_data/dev01`.

_Domain hint: `Development environment seeding / configuration bootstrap for a multi-tenant agent orchestration platform`_

## Responsibility

Contains static JSON seed data for the dev01 development environment, providing initial configurations for agents (orchestrator and specialized agents with capabilities, endpoints, and auth settings) and tenant configurations (LiteLLM proxy, LLM caching, MCP server endpoints, and agent behavior parameters for 'Integration Hub Tenant 1'). This module is isolated with no code dependencies; it is consumed by migration/seeding tooling at deployment time to bootstrap the dev01 environment.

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
| `migrations/seed_data/dev01/agents.json` | Provides seed data configuration for development agents in the dev01 environment, including orche… | — |
| `migrations/seed_data/dev01/tenant_configs.json` | Provides seed data for tenant configuration in the dev01 environment, specifically for 'Integrati… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/migrations__seed_data__dev01.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
