# Module — `migrations`

_Domain hint: `Database schema management / infrastructure`_

## Responsibility

Provides the Alembic database migration infrastructure for the project, including the environment bootstrap (`env.py`) that configures online/offline migration execution against the application's SQLAlchemy metadata, the Mako template used to scaffold new revision files, and README documentation describing the migration workflow. This module is isolated in the dependency graph — it is invoked via the Alembic CLI rather than imported by application code — and integrates with the app's database configuration from `reinvention_ai_integration_hub.tenantconfig.database`.

## Public surface

- `run_migrations_offline`
- `run_migrations_online`

## Collaborators

- `reinvention_ai_integration_hub.tenantconfig.database`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `migrations/README.md` | This file serves as documentation for the Alembic database migration workflow. It explains how to… | — |
| `migrations/env.py` | Alembic migration environment configuration file that sets up and executes database schema migrat… | `run_migrations_offline`, `run_migrations_online` |
| `migrations/script.py.mako` | This file is a Mako template used by Alembic to generate database migration script files. It prov… | — |

---

See also: [Modules index](index.md) — every module in this run.
