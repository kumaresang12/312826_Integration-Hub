# Module — `migrations/seed_data/uat01` (LLD)

The `migrations/seed_data/uat01` module holds JSON fixture files that define the initial state of the UAT deployment: `agents.json` enumerates five specialized agents (orchestrator, architect, developer, tester, devops) with their capabilities, endpoints, runtime parameters, and credentials, while `tenant_configs.json` captures tenant-level defaults for LLM cache settings, MCP server endpoints, fallback agent behavior, agentic mode, and allowed AI models. Both files serve as pure data artifacts consumed by migration or seeding tooling during environment bootstrap—no code lives here, and the module declares neither fan-in nor fan-out, making it a true leaf in the dependency graph.

Because the public surface consists entirely of JSON documents rather than exported symbols, this module cannot be imported by application code; instead, deployment scripts or migration runners read the fixtures at setup time to hydrate database tables or configuration stores. The absence of collaborators and zero coupling underscores its role as a static data repository, cleanly isolated from runtime logic. Developers modifying agent definitions or tenant defaults will work directly with these two files, and changes propagate only when the seeding pipeline next executes against the uat01 target.

For the complete file inventory and line-level responsibility breakdown, consult the **Codebase Guide** entry for `migrations/seed_data/uat01`.

_Domain hint: `Environment seeding / multi-tenant agent platform configuration (UAT deployment)`_

## Responsibility

Provides environment-specific seed data (JSON fixtures) for the `uat01` deployment, defining initial agent registrations (orchestrator, architect, developer, tester, devops) with their capabilities, endpoints, runtime parameters, and credentials, along with tenant configuration defaults such as LLM cache settings, MCP server endpoints, fallback agent behavior, agentic mode, and allowed AI models. This module is a data-only artifact consumed by migration/seeding tooling to bootstrap the uat01 environment.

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
| `migrations/seed_data/uat01/agents.json` | Provides seed data configuration for multiple specialized agents in the uat01 environment, includ… | — |
| `migrations/seed_data/uat01/tenant_configs.json` | Provides seed data for tenant configurations in the devops11 environment. Contains tenant-specifi… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/migrations__seed_data__uat01.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
