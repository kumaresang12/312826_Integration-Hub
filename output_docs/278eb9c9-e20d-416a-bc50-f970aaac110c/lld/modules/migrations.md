# Module — `migrations` (LLD)

The `migrations` directory houses the Alembic environment that drives schema evolution for the project, exposing `run_migrations_offline` and `run_migrations_online` as its public surface. Because Alembic invokes these functions directly from the CLI rather than through application imports, this module registers zero fan-in and zero fan-out in the dependency graph—it sits outside the runtime call tree entirely. The single collaborator, `reinvention_ai_integration_hub.tenantconfig.database`, supplies the SQLAlchemy metadata and engine configuration that `env.py` consumes to connect Alembic's revision tracking to the application's table definitions.

This isolation is deliberate: schema migrations run in a separate operational context (CI pipelines, deployment scripts, developer terminals) and must not couple to business logic or framework initialization paths. The `script.py.mako` template ensures every generated revision file follows a consistent structure, while `README.md` documents the workflow for creating revisions, applying them in staging environments, and handling seed-data updates. Developers onboarding to schema changes will find the command reference and branch-merge instructions in that README critical for avoiding conflicts when multiple feature branches introduce concurrent migrations.

For the full file inventory and individual file purposes within `migrations`, consult the **Codebase Guide** entry for this module.

_Domain hint: `Database schema migration / DevOps tooling`_

## Responsibility

Provides the Alembic database migration infrastructure for the project. Contains the environment configuration (`env.py`) that bootstraps Alembic in offline and online modes using the project's SQLAlchemy metadata and `.env`-driven database URL, a Mako template (`script.py.mako`) used to scaffold new revision files, and developer documentation covering migration workflows, seed data updates, and command usage. This is an isolated tooling module — it is executed by the Alembic CLI rather than imported by application code.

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
| `migrations/README.md` | This file provides comprehensive developer documentation for managing Alembic database migrations… | — |
| `migrations/env.py` | Alembic migration environment configuration file that sets up and executes database schema migrat… | `run_migrations_offline`, `run_migrations_online` |
| `migrations/script.py.mako` | This file is a Mako template used by Alembic to generate database migration scripts. It provides… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/migrations.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
