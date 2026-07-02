# Module — `migrations/seed_data/uat01` (LLD)

The `migrations/seed_data/uat01` module is a leaf in the dependency graph with zero fan-in and zero fan-out, serving exclusively as a static data store for UAT environment provisioning. Its public surface consists of two JSON fixtures—`agents.json` and `tenant_configs.json`—consumed by migration scripts to bootstrap a complete tenant configuration, including orchestrator definitions, LiteLLM proxy settings, semantic caching parameters, and MCP server endpoints. The module exhibits no code-level coupling; it neither imports other modules nor exports programmatic symbols, making it an isolated data artifact in the migration pipeline.

Because this module holds environment-specific fixtures rather than executable logic, its "public surface" is the pair of JSON files themselves, not exported functions or classes. Migration runners read these files directly to seed database tables for the `uat01` tenant, establishing agent capabilities, runtime constraints, and proxy configurations in a single atomic operation. The absence of any collaborators or dependents confirms that this module's role is purely declarative—it defines *what* the UAT environment looks like, while migration orchestration logic elsewhere handles *how* that data reaches the database.

For a complete file listing and detailed responsibility breakdown, see the **Codebase Guide** entry for `migrations/seed_data/uat01`, which enumerates both JSON fixtures and their schema implications.

_Domain hint: `Multi-tenant AI agent platform configuration / UAT environment provisioning`_

## Responsibility

Contains environment-specific seed data (JSON fixtures) for the `uat01` tenant, used during database migrations to bootstrap agent definitions and tenant-level configuration. `agents.json` seeds orchestrator and specialized agent records with their capabilities, endpoints, and runtime settings, while `tenant_configs.json` seeds LiteLLM proxy settings, semantic caching parameters, MCP server endpoints, and agent execution constraints for the tenant. This module is isolated in the dependency graph and serves purely as static data consumed by migration scripts.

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
| `migrations/seed_data/uat01/agents.json` | Provides seed data for agent configurations in the uat01 environment. Defines various agent types… | — |
| `migrations/seed_data/uat01/tenant_configs.json` | Provides seed data configuration for the uat01 tenant environment, specifying LiteLLM proxy setti… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/migrations__seed_data__uat01.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
