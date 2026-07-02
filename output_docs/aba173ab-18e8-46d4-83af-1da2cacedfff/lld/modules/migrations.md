# Module — `migrations` (LLD)

The `migrations` directory provides the Alembic infrastructure that manages database schema evolution and seed data deployment across environments. It exports two primary entry points—`run_migrations_offline` for SQL script generation and `run_migrations_online` for live schema application—alongside the `script.py.mako` template that scaffolds new migration files. The environment configuration in `env.py` bootstraps Alembic by pulling connection metadata from `reinvention_ai_integration_hub.tenantconfig.database`, its sole collaborator, ensuring that migrations run against the correct tenant-specific schema context.

Both fan-in and fan-out are zero, reflecting that this module operates as a standalone tooling layer invoked exclusively via the Alembic CLI rather than imported by application code at runtime. No modules depend on `migrations`, and it declares no module-level dependencies beyond the single collaborator import, which tightly couples migration execution to the application's tenant configuration logic. The public surface is minimal and procedural, consistent with a DevOps utility that lives at the boundary of the codebase rather than participating in domain logic or service orchestration.

The three files—`README.md`, `env.py`, and `script.py.mako`—together form a complete Alembic environment with inline documentation for workflow guidance. For a detailed breakdown of each file's purpose and the migration authoring process, consult the **Codebase Guide** entry for the `migrations` module.

_Domain hint: `Database schema migration / DevOps tooling`_

## Responsibility

Provides the Alembic database migration infrastructure for the project, including the environment configuration (`env.py`) that supports both offline SQL generation and online migration application, a Mako template for scaffolding new migration scripts, and documentation for migration workflows. It bootstraps Alembic against the application's database configuration to manage schema changes and seed data across environments. This module is isolated in the dependency graph and operates as a standalone tooling layer invoked via the Alembic CLI.

## At a glance

| Dimension | Value |
|---|---|
| Files | 3 |
| Public surface | 3 symbol(s) |
| Collaborators | 1 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `run_migrations_offline`
- `run_migrations_online`
- `script.py.mako`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `migrations/README.md` | Documents the Alembic database migration system and provides instructions for creating, applying,… | `Migration files in migrations/versions/`, `Documentation on migration workflows` |
| `migrations/env.py` | This is an Alembic migration environment configuration file that sets up and runs database migrat… | `run_migrations_offline`, `run_migrations_online` |
| `migrations/script.py.mako` | This is a Mako template file used by Alembic to generate new database migration scripts. It provi… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/migrations.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
