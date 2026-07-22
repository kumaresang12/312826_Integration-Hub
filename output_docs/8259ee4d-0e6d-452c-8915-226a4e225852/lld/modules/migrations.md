# Module — `migrations` (LLD)

The `migrations` module at the repository root houses the Alembic migration infrastructure, exposing `run_migrations_offline` and `run_migrations_online` from its `env.py` to drive schema evolution. It carries zero fan-in and zero fan-out within the runtime application graph, reflecting its role as a standalone DevOps tool invoked by developers and CI pipelines rather than application code. The single collaborator—`reinvention_ai_integration_hub.tenantconfig.database`—supplies connection parameters so migrations align with the app's production schema, but no runtime modules depend on this directory, confirming the clean separation between operational tooling and the service boundary.

The public surface consists solely of the two migration-mode entry points: offline generates SQL scripts for manual review, while online applies revisions directly to a live connection. Three files implement the workflow: `env.py` (the Alembic environment), `script.py.mako` (the Mako template for scaffolding new revisions), and `README.md` (developer documentation covering common commands and seed data strategies). Because migrations sit outside the module dependency graph, they will not appear in fan-in or fan-out metrics for any application component, and the responsibility statement clarifies that this is intentional isolation rather than architectural drift.

Refer to the Codebase Guide entry for `migrations` to see the complete file manifest and the purpose summary for each script in the directory.

_Domain hint: `database schema management / DevOps tooling`_

## Responsibility

Provides the Alembic database migration infrastructure for the project, including the migration environment configuration (`env.py`) that supports both offline SQL script generation and online direct-connection migration modes, a Mako template (`script.py.mako`) for scaffolding new revision scripts, and developer documentation (`README.md`) describing migration workflows, seed data management, and common Alembic commands. This module is a standalone operational/tooling component isolated from the runtime application graph, though its `env.py` pulls database configuration from `reinvention_ai_integration_hub.tenantconfig.database` to align migrations with the app's schema.

## At a glance

| Dimension | Value |
|---|---|
| Files | 3 |
| Public surface | 2 symbol(s) |
| Collaborators | 1 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `run_migrations_offline`
- `run_migrations_online`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `migrations/README.md` | This file provides documentation for database migration workflows using Alembic, covering how to… | — |
| `migrations/env.py` | Alembic migration environment configuration file that sets up and executes database schema migrat… | `run_migrations_offline`, `run_migrations_online` |
| `migrations/script.py.mako` | This is a Mako template file used by Alembic to generate Python migration scripts. It provides th… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/migrations.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
