# Module — `migrations` (LLD)

The `migrations` module provides the Alembic database migration infrastructure for the project, exposing `run_migrations_offline` and `run_migrations_online` as its public surface. This module sits at the boundary of the build-time toolchain rather than the runtime application: it records zero fan-in and zero fan-out because the Alembic CLI invokes `env.py` directly, rather than any application code importing these functions. The single collaborator, `reinvention_ai_integration_hub.tenantconfig.database`, supplies the SQLAlchemy metadata and connection configuration that the migration environment requires to execute schema revisions against the correct database.

The module comprises three files: `env.py` (the environment bootstrap), `script.py.mako` (the Mako template for scaffolding new revision files), and `README.md` (workflow documentation). Because this infrastructure is invoked out-of-band via the CLI, no other modules depend on it at import time, and it depends on no other modules in the graph—only the one external collaborator path for database configuration. This isolation is typical for migration tooling, but it means developers unfamiliar with Alembic may not discover the module through normal code navigation.

For the complete file inventory and per-file purpose annotations, see the Codebase Guide entry for the `migrations` module.

_Domain hint: `Database schema management / infrastructure`_

## Responsibility

Provides the Alembic database migration infrastructure for the project, including the environment bootstrap (`env.py`) that configures online/offline migration execution against the application's SQLAlchemy metadata, the Mako template used to scaffold new revision files, and README documentation describing the migration workflow. This module is isolated in the dependency graph — it is invoked via the Alembic CLI rather than imported by application code — and integrates with the app's database configuration from `reinvention_ai_integration_hub.tenantconfig.database`.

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
| `migrations/README.md` | This file serves as documentation for the Alembic database migration workflow. It explains how to… | — |
| `migrations/env.py` | Alembic migration environment configuration file that sets up and executes database schema migrat… | `run_migrations_offline`, `run_migrations_online` |
| `migrations/script.py.mako` | This file is a Mako template used by Alembic to generate database migration script files. It prov… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/migrations.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
