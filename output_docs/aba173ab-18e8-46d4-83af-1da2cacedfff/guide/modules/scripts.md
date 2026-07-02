# Module — `scripts`

_Domain hint: `Database migration tooling / DevOps`_

## Responsibility

Provides operational/maintenance scripts for the project, currently a standalone utility that verifies whether the database's Alembic migration state matches the latest head revision. It is isolated from the rest of the codebase (no fan-in or fan-out) and is intended to be run directly as a CLI check, likely in CI or deployment pipelines.

## Public surface

- `check_migration_state`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `scripts/check_migration_state.py` | This file provides a script to verify that the database's Alembic migration state matches the lat… | `check_migration_state` |

---

See also: [Modules index](index.md) — every module in this run.
