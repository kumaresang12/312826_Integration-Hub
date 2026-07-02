# Module — `migrations/seed_data/demo01` (LLD)

The `migrations/seed_data/demo01` directory serves as a static data module for provisioning a demo tenant environment in the multi-tenant AI agent platform, exposing two JSON fixtures: `agents.json` and `tenant_configs.json`. These files define a baseline configuration encompassing agent execution parameters, LiteLLM proxy endpoints, semantic LLM cache settings, and MCP server URLs, intended for consumption by database migration or seeding scripts during environment bootstrap. With zero fan-in and zero fan-out, this module sits entirely outside the runtime dependency graph—no code imports it, and it imports nothing—making it a pure data artifact rather than a programmatic collaborator.

The public surface consists solely of the two JSON files themselves, which seeding infrastructure reads declaratively rather than through module boundaries. This isolation is typical for seed data modules: they exist to be ingested by migration tooling, not referenced by application code, so the absence of dependent modules is expected rather than a smell. The directory contains no degraded files and carries no direct collaborators, reinforcing its role as a leaf data source consumed only during provisioning workflows.

For a complete file listing and schema details of the agent and tenant configuration structures, consult the Codebase Guide entry for `migrations/seed_data/demo01`, which enumerates the JSON payloads and their intended usage within the seeding pipeline.

_Domain hint: `Database seeding / demo environment provisioning for a multi-tenant AI agent platform`_

## Responsibility

Provides static seed data (JSON files) for the demo01 tenant environment, containing initial agent configurations and tenant-level settings such as LiteLLM proxy settings, semantic LLM cache, MCP server URLs, and agent execution parameters. This module is consumed by database migration or seeding scripts to populate a demo/testing environment with a functional baseline configuration.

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
| `migrations/seed_data/demo01/agents.json` | Provides seed data defining agent configurations for the demo01 environment, including agent capa… | `Agent configuration records` |
| `migrations/seed_data/demo01/tenant_configs.json` | Defines tenant configuration for demo01 environment, including LiteLLM proxy settings, LLM cache… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/migrations__seed_data__demo01.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
