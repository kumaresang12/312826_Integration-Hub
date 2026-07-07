# Module — `migrations/seed_data/demo02` (LLD)

The `migrations/seed_data/demo02` module is a leaf data fixture set that carries zero fan-in and zero fan-out, holding two static JSON files—`agents.json` and `tenant_configs.json`—used by migration tooling to bootstrap the demo02 environment during database seeding. With no code-level collaborators or programmatic dependencies, this module operates in isolation; its public surface consists entirely of declarative configuration consumed by external migration runners rather than imported or linked by other modules. The JSON files define agent capabilities, endpoint routing, runtime parameters, and tenant-scoped LLM cache options, MCP server endpoints, and allowed model lists, establishing the initial state for a multi-tenant agentic AI platform deployment.

Because this module has no fan-in or fan-out, it represents a pure data boundary—migration scripts read these JSON artifacts at runtime without importing symbols or establishing compile-time coupling. The absence of dependent modules signals that seeding logic resides upstream (likely in a separate migration orchestrator or CLI entrypoint) and treats these files as opaque payloads rather than collaborators. This isolation pattern is typical for environment-specific seed data, allowing the demo02 fixture set to evolve independently of application code, though it also means changes here propagate only when migrations run rather than at build time.

For the complete file listing and individual file purposes within `migrations/seed_data/demo02`, consult the **Codebase Guide** entry for this module, which enumerates both JSON fixtures and their structural intent.

_Domain hint: `Database migrations / environment seeding for a multi-tenant agentic AI platform`_

## Responsibility

Provides static JSON seed data for the demo02 environment, defining initial agent configurations (capabilities, endpoints, runtime parameters, credentials) and tenant configurations (LLM cache options, MCP server endpoints, fallback behavior, agentic mode, allowed models) used to bootstrap the system during migrations. This module is isolated with no code-level dependencies and is consumed by migration/seeding tooling at runtime.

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
| `migrations/seed_data/demo02/tenant_configs.json` | Provides seed data for tenant configurations in the devops11 environment. Contains tenant-specifi… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/migrations__seed_data__demo02.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
