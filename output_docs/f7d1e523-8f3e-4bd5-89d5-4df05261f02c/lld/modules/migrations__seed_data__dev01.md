# Module — `migrations/seed_data/dev01` (LLD)

The `migrations/seed_data/dev01` module holds JSON configuration artifacts for bootstrapping a development environment with pre-configured agents and tenant settings. Its public surface consists of `agents.json` (defining orchestrator, architect, implementation, testing, deployment, and monitoring agents) and `tenant_configs.json` (establishing `ihtenant1` with LLM cache endpoints, MCP server URLs, and allowed model lists). Both fan-in and fan-out are zero because these files are not imported by application code; instead, they are read by external migration or seeding tooling that hydrates the database at deployment time.

This isolation makes the module a pure data artifact with no runtime collaborators and no risk of coupling to the running system. The trade-off is that changes to schema or seed structure require coordination with the tooling that consumes these files, and there is no compile-time verification of the JSON payloads. Because the module carries no logic and no imports, it serves as a static dependency of the deployment pipeline rather than a code dependency of other modules.

For the complete file listing and line-level annotations, consult the **Codebase Guide** entry for `migrations/seed_data/dev01`.

_Domain hint: `Environment seed data / configuration for multi-agent tenant platform (dev01)`_

## Responsibility

Holds JSON seed data for the dev01 development environment, providing initial configuration for agents (orchestrator, architect, implementation, testing, deployment, monitoring) and tenant setup (ihtenant1) including LLM cache, MCP server endpoints, and allowed models. This module is isolated in the dependency graph and is consumed externally by migration/seeding tooling rather than imported by other code modules.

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
| `migrations/seed_data/dev01/agents.json` | Provides seed data configuration for development environment agents, defining multiple specialize… | — |
| `migrations/seed_data/dev01/tenant_configs.json` | Provides seed configuration data for tenant 'ihtenant1' in the dev01 environment, including LLM c… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/migrations__seed_data__dev01.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
