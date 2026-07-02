# Module — `migrations/seed_data/devops11` (LLD)

The `migrations/seed_data/devops11` directory is a leaf module containing exactly two JSON files—`agents.json` and `tenant_configs.json`—that together define the static bootstrap configuration for the `devops11` tenant. With zero fan-in and zero fan-out, this module has no collaborators in the codebase; it exists solely to be read by migration or seeding scripts during environment provisioning. Its responsibility is to declaratively specify the multi-agent platform roster (orchestrator plus specialized code analyzer, deployment, and monitoring agents) and the tenant-wide settings (LiteLLM proxy endpoints, semantic cache parameters, MCP server URLs, and agent execution limits).

Because this module exports only data files rather than code symbols, its public surface consists of the two JSON artifacts themselves. Migration tooling will parse these files to hydrate the database, establishing both the agent topology and the runtime configuration that other parts of the system will later query. The absence of dependencies means changes here affect only the seeding process, not runtime modules, reducing the risk of cascading regressions.

For the full file inventory and detailed per-file purpose statements, consult the **Codebase Guide** entry for `migrations/seed_data/devops11`.

_Domain hint: `DevOps multi-agent platform seed/configuration data`_

## Responsibility

Provides static JSON seed data for the `devops11` environment/tenant, defining both the roster of DevOps agents (an orchestrator plus specialized code analyzer, deployment, and monitoring agents with their capabilities, API endpoints, and runtime parameters) and the tenant-level configuration (LiteLLM proxy settings, semantic LLM cache, MCP server URLs, and agent execution parameters). As an isolated seed module with no code dependencies, it is consumed by migration/bootstrap tooling to populate the database for the devops11 tenant.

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
| `migrations/seed_data/devops11/agents.json` | Provides seed data configuration for multiple DevOps agents in the devops11 environment, includin… | — |
| `migrations/seed_data/devops11/tenant_configs.json` | Defines tenant configuration for the devops11 environment, specifying LiteLLM proxy settings, LLM… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/migrations__seed_data__devops11.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
