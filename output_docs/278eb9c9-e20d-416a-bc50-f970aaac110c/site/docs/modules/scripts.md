# Module — `scripts`

_Domain hint: `database migration / deployment tooling`_

## Responsibility

Provides operational scripts for the project; currently contains a standalone CLI utility (`check_migration_state.py`) that connects to the database and compares the applied Alembic revision against the expected head revision, exiting with an error if the schema is out of date. The module is isolated in the dependency graph, meaning it is not imported by other application code and is intended to be executed directly (e.g., in CI or deployment health checks).

## Public surface

- `check_migration_state`

## Collaborators

- `alembic`
- `sqlalchemy`
- `dotenv`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `scripts/check_migration_state.py` | This file provides a command-line script to verify that the database migration state is up-to-dat… | `check_migration_state` |

---

See also: [Modules index](index.md) — every module in this run.
