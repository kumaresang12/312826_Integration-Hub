# Module — `migrations/seed_data/devops11` (LLD)

The `migrations/seed_data/devops11` module carries zero fan-in and zero fan-out, making it a true leaf in the dependency graph—no code imports it, and it imports nothing. Its sole public surface is `agents.json`, a static fixture declaring agent configurations (identity, provider, protocol, skills, runtime, lifecycle status) that bootstrap tenant agent records in the devops11 environment. This isolation is intentional: the module functions as a read-only data source consumed by migration or seeding tooling outside the runtime dependency tree, decoupling seed data versioning from application logic.

Because no collaborators appear in the substrate, this module cannot introduce coupling or layering violations. The trade-off is discoverability: engineers unfamiliar with the migration toolchain may wonder how `agents.json` reaches the database, since the answer lies in orchestration scripts rather than import statements. The single-file structure and environment-specific naming (`devops11`) suggest per-tenant or per-environment seed partitioning, which scales linearly but requires discipline to keep fixtures synchronized with schema evolution.

For the complete file listing and change history, see the **Codebase Guide** entry for `migrations/seed_data/devops11`.

_Domain hint: `DevOps agent registry / seed data for a multi-tenant agent orchestration platform`_

## Responsibility

Provides seed data for the devops11 environment, specifically a JSON fixture describing agent configurations (identity, provider, protocol, skills, runtime, and lifecycle status) used to bootstrap agent records for a tenant. This module is isolated in the dependency graph and functions purely as a static data source consumed by migration/seeding tooling.

## At a glance

| Dimension | Value |
|---|---|
| Files | 1 |
| Public surface | 1 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `agents.json`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `migrations/seed_data/devops11/agents.json` | Provides seed data for agents in the devops11 environment. Contains agent configurations includin… | `agent_id`, `agent_name`, `display_name`, … (+19) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/migrations__seed_data__devops11.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
