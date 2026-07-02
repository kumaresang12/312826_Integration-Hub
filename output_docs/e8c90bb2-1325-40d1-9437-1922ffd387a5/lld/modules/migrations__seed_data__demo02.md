# Module — `migrations/seed_data/demo02` (LLD)

The `migrations/seed_data/demo02` module is a zero-dependency leaf holding static JSON fixtures that bootstrap the demo02 tenant environment. Its public surface comprises two data files: `agents.json` defines the agent catalog (capabilities, API endpoints, runtime parameters, credentials) and `tenant_configs.json` specifies tenant-wide settings (LLM cache behavior, MCP server URLs, fallback agent selection, agentic mode toggles, allowed models). Both files are consumed by migration or bootstrap tooling outside this module; the module itself has no fan-in or fan-out to other code modules, making it a pure data artifact in the dependency graph.

Because the public surface is JSON rather than executable symbols, this module decouples environment provisioning from application logic—changes to demo02's agent roster or tenant policy require only edits to these fixtures, with no recompilation or code review of calling modules. The absence of collaborators confirms that the module carries no side-effect surface and participates in no cyclic neighborhoods. Readers seeking the full file inventory and per-file responsibility statements should consult the Codebase Guide entry for `migrations/seed_data/demo02`.

_Domain hint: `Database seeding / environment bootstrap for a multi-tenant agent platform`_

## Responsibility

Provides static JSON seed data for the 'demo02' demonstration environment, supplying initial agent definitions (capabilities, API endpoints, runtime parameters, credentials) via `agents.json` and tenant-level configuration (LLM cache settings, MCP server URLs, fallback agent, agentic mode, allowed models) via `tenant_configs.json`. This module is an isolated data-only asset consumed by migration/bootstrap tooling to initialize the demo02 environment.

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
| `migrations/seed_data/demo02/agents.json` | Provides seed data configuration for multiple specialized agents in the demo02 environment, defin… | — |
| `migrations/seed_data/demo02/tenant_configs.json` | Defines tenant configuration data for the demo02 environment, specifying LLM cache settings, MCP… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/migrations__seed_data__demo02.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
