# Module — `scripts`

_Domain hint: `Database migration tooling / DevOps utilities`_

## Responsibility

Provides operational/maintenance scripts for the project, currently containing a standalone utility (`check_migration_state.py`) that verifies whether the database's current Alembic migration matches the expected head revision. This module is isolated in the dependency graph and is intended to be invoked directly as a CLI tool rather than imported by other modules.

## Public surface

- `check_migration_state`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `scripts/check_migration_state.py` | This file provides a script to verify that the database migration state is up-to-date with the Al… | `check_migration_state` |

---

See also: [Modules index](index.md) — every module in this run.
