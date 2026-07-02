# Module — `migrations` (LLD)

The `migrations` module lives at the repository root and carries the Alembic database migration infrastructure: it exports `run_migrations_offline` and `run_migrations_online` entry points that bootstrap schema evolution in SQL-generation and live-connection modes respectively. Unlike application modules, this code sits at fan-in and fan-out zero—it is invoked externally via the Alembic CLI rather than imported by other Python modules, making it a side-effect surface that operates outside the runtime dependency graph. At runtime `env.py` pulls configuration from `reinvention_ai_integration_hub.tenantconfig.database`, establishing the single inbound collaborator relationship visible in the substrate.

The public surface is deliberately narrow: the two exported functions encapsulate the full environment setup for offline SQL script generation and online transactional migration execution, hiding the Mako template scaffolding (`script.py.mako`) and README documentation from callers. This isolation is intentional—migrations are a build-time or deploy-time concern, and keeping them decoupled from application logic prevents accidental runtime dependencies on schema-versioning machinery that should never appear in request-handling code paths.

For the complete file manifest and further detail on migration workflows, see the Codebase Guide entry for the `migrations` module, which enumerates `env.py`, `script.py.mako`, and the usage README that documents CLI conventions for developers adding new revisions.

_Domain hint: `Database schema versioning and migration management`_

## Responsibility

Provides the Alembic database migration infrastructure for the project. Contains the migration environment configuration (`env.py`) that bootstraps schema migrations in both offline (SQL generation) and online (live DB connection) modes, the Mako template (`script.py.mako`) used to scaffold new revision files, and a README documenting migration workflows and CLI usage. This module is isolated in the dependency graph — it is invoked externally via the Alembic CLI rather than imported by other application modules, though at runtime it pulls database configuration from `reinvention_ai_integration_hub.tenantconfig.database`.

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
| `migrations/README.md` | This README file documents the Alembic database migration system, explaining workflows for schema… | — |
| `migrations/env.py` | This is an Alembic migration environment file that configures and runs database migrations in eit… | `run_migrations_offline`, `run_migrations_online` |
| `migrations/script.py.mako` | This is a Mako template file used by Alembic to generate Python migration scripts. It provides th… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/migrations.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
