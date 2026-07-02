# Module — `migrations/seed_data/dev01` (LLD)

The `migrations/seed_data/dev01` directory is a leaf data module with zero fan-in and zero fan-out, supplying static JSON files that define the initial state of the dev01 development environment rather than participating in runtime module dependencies. Its public surface consists of `agents.json` (specifying orchestrator and specialized agent configurations including capabilities, endpoints, skills, and runtime parameters) and `tenant_configs.json` (LiteLLM proxy settings, LLM cache with semantic reranking, MCP server URLs, and agent behavior overrides). Because this module declares no collaborators and has no dependent modules, it exists purely as a data artifact consumed by migration or seeding infrastructure outside the application's module graph.

The absence of code-level dependencies reflects the module's role as an environment-specific fixture rather than a reusable library; the JSON files are read by database initialization scripts or migration runners that live elsewhere in the codebase. This isolation is appropriate for environment-specific seed data, though the lack of inbound references means the module's usage must be discovered by examining the migration tooling's file-loading logic rather than through static dependency analysis. Readers should expect these files to be read exactly once during environment bootstrap, then remain dormant until the next database reset.

For the complete file listing and individual file responsibilities within `migrations/seed_data/dev01`, see the corresponding entry in the Codebase Guide.

_Domain hint: `Database migrations / environment seed data for a multi-tenant agent orchestration platform`_

## Responsibility

Provides static JSON seed data for initializing the dev01 development environment database. Contains agent configurations (orchestrator and specialized agents with capabilities, endpoints, skills, and runtime settings) and tenant configurations (LiteLLM proxy settings, LLM cache with semantic reranking, MCP server URLs, and agent behavior parameters). This module is a leaf data artifact consumed by migration/seeding tooling rather than by other code modules.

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
| `migrations/seed_data/dev01/agents.json` | Provides seed data for agent configurations in the dev01 environment. Defines multiple agents (or… | — |
| `migrations/seed_data/dev01/tenant_configs.json` | Provides tenant configuration seed data for the dev01 environment, defining LiteLLM proxy setting… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/migrations__seed_data__dev01.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
