# Module — `migrations/seed_data/devops11` (LLD)

The `migrations/seed_data/devops11` directory is a leaf module with zero fan-in and zero fan-out, supplying static JSON fixtures that bootstrap a multi-tenant agent platform's `devops11` environment. Its public surface—`agents.json` and `tenant_configs.json`—declares orchestrator, architect, developer, tester, and ops agents alongside tenant-level runtime policies (LLM caching, MCP server endpoints, fallback behavior, agentic mode flags, allowed AI models). Because no other module imports from this directory, the seed data is consumed by external migration or database initialization tooling that lives outside the analyzed codebase, making this a pure data boundary with no coupling to application logic.

The absence of collaborators confirms the module's role as a passive configuration artifact rather than an active participant in runtime flows. Keeping such fixtures isolated prevents accidental drift when shared constants or service locators might otherwise inject coupling; the trade-off is that schema changes in the agent or tenant domain models must be manually synchronized with these JSON files, since no type-checked import enforces the contract. When onboarding, treat this module as read-only reference data that shapes environment behavior without contributing to the call graph.

For the complete file inventory and per-file summaries, consult the **Codebase Guide** entry for `migrations/seed_data/devops11`.

_Domain hint: `DevOps environment provisioning / multi-tenant agent platform seed data`_

## Responsibility

Provides static JSON seed data for initializing the `devops11` environment. Contains bootstrap definitions for specialized agents (orchestrator, architect, developer, tester, ops) with their capabilities, endpoints, and runtime settings, along with tenant-level configurations covering LLM caching, MCP server endpoints, fallback agent behavior, agentic mode, and allowed AI models. This module is isolated in the dependency graph and is consumed by external migration or seeding tooling rather than importing from other modules.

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
| `migrations/seed_data/devops11/agents.json` | Provides seed data for agent configurations in the devops11 environment. Defines multiple special… | — |
| `migrations/seed_data/devops11/tenant_configs.json` | Provides seed data for tenant configurations in the devops11 environment. Contains tenant-specifi… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/migrations__seed_data__devops11.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
