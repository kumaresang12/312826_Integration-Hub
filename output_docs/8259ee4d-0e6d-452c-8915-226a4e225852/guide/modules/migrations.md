# Module — `migrations`

_Domain hint: `database schema management / DevOps tooling`_

## Responsibility

Provides the Alembic database migration infrastructure for the project, including the migration environment configuration (`env.py`) that supports both offline SQL script generation and online direct-connection migration modes, a Mako template (`script.py.mako`) for scaffolding new revision scripts, and developer documentation (`README.md`) describing migration workflows, seed data management, and common Alembic commands. This module is a standalone operational/tooling component isolated from the runtime application graph, though its `env.py` pulls database configuration from `reinvention_ai_integration_hub.tenantconfig.database` to align migrations with the app's schema.

## Public surface

- `run_migrations_offline`
- `run_migrations_online`

## Collaborators

- `reinvention_ai_integration_hub.tenantconfig.database`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `migrations/README.md` | This file provides documentation for database migration workflows using Alembic, covering how to… | — |
| `migrations/env.py` | Alembic migration environment configuration file that sets up and executes database schema migrat… | `run_migrations_offline`, `run_migrations_online` |
| `migrations/script.py.mako` | This is a Mako template file used by Alembic to generate Python migration scripts. It provides th… | — |

---

See also: [Modules index](index.md) — every module in this run.
