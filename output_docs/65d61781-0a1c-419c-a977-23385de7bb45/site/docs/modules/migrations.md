# Module — `migrations`

_Domain hint: `Database schema versioning and migration management`_

## Responsibility

Provides the Alembic database migration infrastructure for the project. Contains the migration environment configuration (`env.py`) that bootstraps schema migrations in both offline (SQL generation) and online (live DB connection) modes, the Mako template (`script.py.mako`) used to scaffold new revision files, and a README documenting migration workflows and CLI usage. This module is isolated in the dependency graph — it is invoked externally via the Alembic CLI rather than imported by other application modules, though at runtime it pulls database configuration from `reinvention_ai_integration_hub.tenantconfig.database`.

## Public surface

- `run_migrations_offline`
- `run_migrations_online`

## Collaborators

- `reinvention_ai_integration_hub.tenantconfig.database`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `migrations/README.md` | This README file documents the Alembic database migration system, explaining workflows for schema… | — |
| `migrations/env.py` | This is an Alembic migration environment file that configures and runs database migrations in eit… | `run_migrations_offline`, `run_migrations_online` |
| `migrations/script.py.mako` | This is a Mako template file used by Alembic to generate Python migration scripts. It provides th… | — |

---

See also: [Modules index](index.md) — every module in this run.
