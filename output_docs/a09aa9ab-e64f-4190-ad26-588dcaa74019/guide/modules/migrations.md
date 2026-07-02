# Module — `migrations`

_Domain hint: `Database schema management / DevOps tooling`_

## Responsibility

Provides the Alembic database migration infrastructure for the project, including environment configuration (`env.py`) that supports both offline SQL generation and online direct-connection migration modes, a Mako template (`script.py.mako`) for scaffolding new revision scripts, and documentation for migration workflows and seeding. This module is isolated in the dependency graph and serves as a standalone tooling entry point invoked via the Alembic CLI rather than imported by application code.

## Public surface

- `run_migrations_offline`
- `run_migrations_online`

## Collaborators

- `reinvention_ai_integration_hub.tenantconfig.database`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `migrations/README.md` | This README file documents the database migration system, explaining how to use Alembic for schem… | — |
| `migrations/env.py` | Alembic migration environment configuration file that sets up and executes database schema migrat… | `run_migrations_offline`, `run_migrations_online` |
| `migrations/script.py.mako` | This is a Mako template file used by Alembic to generate new database migration scripts. It provi… | — |

---

See also: [Modules index](index.md) — every module in this run.
