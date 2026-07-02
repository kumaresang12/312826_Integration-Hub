# Module — `migrations/seed_data/devops11` (LLD)

The `migrations/seed_data/devops11` directory holds static JSON artifacts that provision a complete DevOps tenant environment during database seeding. Its public surface—`agents.json` and `tenant_configs.json`—declares orchestrator and specialized agent definitions alongside tenant-wide proxy and cache settings, yet it exports no code symbols and sits at zero fan-in and zero fan-out. This isolation is intentional: the module serves as a data payload consumed by migration tooling rather than a runtime dependency, avoiding coupling to the application's import graph while ensuring reproducible environment bootstraps.

Both files supply declarative configuration that seed scripts parse to populate agent registries and tenant parameters. `agents.json` enumerates agent capabilities, skill bindings, and endpoint routing for the orchestrator and its subordinate agents; `tenant_configs.json` specifies LiteLLM proxy coordinates, MCP server URIs, and cache policies. Because no other module depends on this directory at compile time, changes to the devops11 tenant profile remain scoped to migration workflows and do not ripple through the codebase, keeping the side-effect surface narrow.

For the complete file inventory and per-file purpose statements that detail the schema of each JSON artifact, consult the **Codebase Guide** entry for `migrations/seed_data/devops11`.

_Domain hint: `DevOps tenant provisioning / agent orchestration seed data`_

## Responsibility

Provides static JSON seed data for the `devops11` tenant environment, supplying initial agent definitions (an orchestrator plus specialized agents with capabilities, endpoints, skills, and runtime settings) and tenant configuration (LiteLLM proxy settings, LLM cache, MCP server endpoints, agent behavior parameters). This module is isolated in the dependency graph and is consumed by database migration/seeding processes rather than imported as code.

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
| `migrations/seed_data/devops11/agents.json` | Provides seed data defining agent configurations for the devops11 environment, including an orche… | — |
| `migrations/seed_data/devops11/tenant_configs.json` | Provides tenant configuration data for the devops11 environment, defining LiteLLM proxy settings,… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/migrations__seed_data__devops11.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
