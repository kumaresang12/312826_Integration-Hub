# Module — `migrations/seed_data/demo02` (LLD)

The `migrations/seed_data/demo02` directory is a leaf module with zero fan-in and zero fan-out, serving as a static data depot rather than a code dependency. Its responsibility is to supply JSON fixtures—`agents.json` and `tenant_configs.json`—that database migrations consume to bootstrap a working demonstration environment with tenant infrastructure (LiteLLM proxy URLs, semantic caching toggles, MCP server endpoints) and a roster of specialized agents, each carrying capabilities and runtime parameters. Because this module sits outside the import graph, it poses no coupling risk to application code; migrations read these files at setup time, leaving the runtime dependency surface unchanged.

The public surface consists solely of the two JSON documents, which define orchestrator agents alongside their specialized counterparts and the tenant-level configuration that governs execution policy. No other modules in the codebase depend on or are depended upon by `migrations/seed_data/demo02`, confirming its role as a fixture capsule rather than a shared library. This isolation simplifies reasoning about side effects: changes to demo seed data cannot propagate compile-time breakage, though they will alter the state of any environment that runs the corresponding migration.

For the full file manifest and per-file purpose descriptions, see the **Codebase Guide** entry for `migrations/seed_data/demo02`.

_Domain hint: `Database migration seed data for multi-tenant AI agent platform (demo environment)`_

## Responsibility

Provides seed data files for the demo02 demonstration environment used during database migrations. Contains JSON fixtures defining tenant infrastructure configuration (LiteLLM proxy, semantic LLM caching, MCP server URLs, agent execution parameters) and a set of agents (orchestrator plus specialized agents with capabilities, API endpoints, and runtime settings) to bootstrap a working demo tenant. This module is isolated in the dependency graph and is consumed at migration time rather than by direct code imports.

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
| `migrations/seed_data/demo02/agents.json` | Provides seed data for initializing agent configurations in the demo02 demonstration environment.… | — |
| `migrations/seed_data/demo02/tenant_configs.json` | Defines tenant configuration for the demo02 environment, specifying LiteLLM proxy settings, LLM c… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/migrations__seed_data__demo02.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
