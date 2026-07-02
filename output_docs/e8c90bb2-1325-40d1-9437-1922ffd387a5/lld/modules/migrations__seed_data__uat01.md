# Module — `migrations/seed_data/uat01` (LLD)

The `migrations/seed_data/uat01` directory functions as a leaf module with zero fan-in and zero fan-out, supplying static JSON artifacts that bootstrap the UAT environment rather than executable code. Its responsibility is narrowly scoped: `agents.json` enumerates five agent registrations (orchestrator, architect, developer, tester, devops) while `tenant_configs.json` carries LLM cache endpoints, MCP server URLs, fallback agent mappings, and model whitelists for the `ihtenant1` tenant. Because no other module imports from this path, the data files constitute the entire public surface and are consumed directly by migration or seed tooling outside the module graph.

The absence of collaborators and dependencies makes this a pure data artifact with no coupling to application logic, which simplifies versioning but also means changes to the JSON schema must be coordinated manually with whatever bootstrap scripts read these files. The isolated position in the module lattice ensures that schema drift or malformed JSON will surface at environment standup time rather than at compile time, a trade-off typical of configuration-driven bootstrapping strategies.

For the complete file inventory and any additional JSON schemas within this module, refer to the **Codebase Guide** entry for `migrations/seed_data/uat01`.

_Domain hint: `Environment bootstrapping / seed data for a multi-tenant agentic AI platform (UAT environment)`_

## Responsibility

Provides static JSON seed data for the uat01 environment, defining initial agent registrations (orchestrator, architect, developer, tester, devops) and tenant-specific configuration for the `ihtenant1` tenant (LLM cache settings, MCP server URLs, fallback agents, agentic mode, allowed models). This module is a data-only, isolated resource with no code dependencies, consumed by migration or bootstrap tooling to populate the uat01 environment.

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
| `migrations/seed_data/uat01/tenant_configs.json` | Provides seed configuration data for the 'ihtenant1' tenant in the uat01 environment, including L… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/migrations__seed_data__uat01.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
