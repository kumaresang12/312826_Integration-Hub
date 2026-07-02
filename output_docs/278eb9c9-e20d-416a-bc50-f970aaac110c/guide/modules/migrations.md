# Module — `migrations`

_Domain hint: `Database schema migration / DevOps tooling`_

## Responsibility

Provides the Alembic database migration infrastructure for the project. Contains the environment configuration (`env.py`) that bootstraps Alembic in offline and online modes using the project's SQLAlchemy metadata and `.env`-driven database URL, a Mako template (`script.py.mako`) used to scaffold new revision files, and developer documentation covering migration workflows, seed data updates, and command usage. This is an isolated tooling module — it is executed by the Alembic CLI rather than imported by application code.

## Public surface

- `run_migrations_offline`
- `run_migrations_online`

## Collaborators

- `reinvention_ai_integration_hub.tenantconfig.database`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `migrations/README.md` | This file provides comprehensive developer documentation for managing Alembic database migrations… | — |
| `migrations/env.py` | Alembic migration environment configuration file that sets up and executes database schema migrat… | `run_migrations_offline`, `run_migrations_online` |
| `migrations/script.py.mako` | This file is a Mako template used by Alembic to generate database migration scripts. It provides… | — |

---

See also: [Modules index](index.md) — every module in this run.
