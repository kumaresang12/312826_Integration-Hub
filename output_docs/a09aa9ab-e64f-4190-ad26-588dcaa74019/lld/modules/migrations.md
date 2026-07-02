# Module — `migrations` (LLD)

The `migrations` module provides the Alembic infrastructure for managing database schema evolution, exposing two entry points: `run_migrations_offline` for SQL script generation and `run_migrations_online` for direct connection execution. Both modes are configured in `env.py`, which imports `reinvention_ai_integration_hub.tenantconfig.database` to wire up the target metadata and connection string but otherwise operates in isolation from the application's runtime dependency graph. With fan-in and fan-out both at zero, this module functions as a standalone tooling surface invoked exclusively through the Alembic CLI (`alembic upgrade head`, `alembic revision --autogenerate`) rather than programmatically by other modules.

The public surface is minimal by design: the two `run_migrations_*` callables are consumed by Alembic's own command dispatcher, not by application imports. The `script.py.mako` template scaffolds new revision files, and `README.md` documents the workflow for developers who need to author or apply migrations. Because no other module depends on `migrations` and `migrations` depends on no peer modules, schema changes remain decoupled from business logic—though teams should note that the single collaborator reference means the database configuration must remain stable or coordinated with migration scripts to avoid runtime/migration drift.

Refer to the **Codebase Guide** entry for `migrations` for the complete file manifest and per-file purpose annotations, including the Mako template structure and seed data instructions embedded in the README.

_Domain hint: `Database schema management / DevOps tooling`_

## Responsibility

Provides the Alembic database migration infrastructure for the project, including environment configuration (`env.py`) that supports both offline SQL generation and online direct-connection migration modes, a Mako template (`script.py.mako`) for scaffolding new revision scripts, and documentation for migration workflows and seeding. This module is isolated in the dependency graph and serves as a standalone tooling entry point invoked via the Alembic CLI rather than imported by application code.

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
| `migrations/README.md` | This README file documents the database migration system, explaining how to use Alembic for schem… | — |
| `migrations/env.py` | Alembic migration environment configuration file that sets up and executes database schema migrat… | `run_migrations_offline`, `run_migrations_online` |
| `migrations/script.py.mako` | This is a Mako template file used by Alembic to generate new database migration scripts. It provi… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/migrations.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
