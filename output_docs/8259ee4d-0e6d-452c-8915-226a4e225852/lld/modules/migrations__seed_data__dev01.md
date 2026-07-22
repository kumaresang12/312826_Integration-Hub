# Module — `migrations/seed_data/dev01` (LLD)

The `migrations/seed_data/dev01` directory holds JSON fixtures that define the initial state for a development database instance, specifically `agents.json` (AI agent definitions) and `tenant_configs.json` (per-tenant LLM cache, MCP server endpoints, and model allowlists). Both files form the module's public surface, consumed by migration tooling during database bootstraps but never imported as code; the zero fan-in and zero fan-out reflect this data-only role. No collaborators appear because these are static JSON assets rather than executable modules that import or export symbols.

The module's isolation in the import graph is by design: seed data lives outside the application's runtime dependency tree, ensuring that schema evolution in the codebase does not inadvertently couple to fixtures intended solely for local development. The naming convention `dev01` signals environment-specific data, implying that parallel directories (e.g., `dev02`, `staging01`) likely exist for other deployment targets. If the fixtures drift from the actual schema enforced by migration scripts, the tooling will surface errors at apply-time rather than compile-time, so keeping these JSON structures aligned with the corresponding schema definitions is a manual governance concern.

For the list of files inside this module and their individual purposes, see the **Codebase Guide** entry for `migrations/seed_data/dev01`.

_Domain hint: `Database seed data / migrations for a multi-tenant AI agent platform (dev environment)`_

## Responsibility

Holds JSON seed data fixtures for the 'dev01' development environment, providing initial configuration records for AI agents (`agents.json`) and per-tenant settings (`tenant_configs.json`) such as LLM cache, MCP server endpoints, and allowed models. Consumed by migration tooling to bootstrap a dev database; the module is isolated in the import graph since it contains only static data files.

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
| `migrations/seed_data/dev01/agents.json` | Provides seed data for AI agent configurations in the 'dev01' environment. Defines multiple speci… | — |
| `migrations/seed_data/dev01/tenant_configs.json` | Provides seed configuration data for tenant 'ihtenant1' in the dev01 environment, including LLM c… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/migrations__seed_data__dev01.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
