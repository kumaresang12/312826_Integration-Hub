# Module — `scripts`

_Domain hint: `database migration tooling / DevOps`_

## Responsibility

Provides standalone operational scripts for the project. Currently contains a single utility, `check_migration_state.py`, which verifies whether the database schema is aligned with the latest Alembic migration head by querying the `alembic_version` table and comparing against the Alembic script directory's head revision. The module is isolated in the dependency graph, indicating these scripts are invoked directly (e.g., via CLI or CI) rather than imported by other application code.

## Public surface

- `check_migration_state`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `scripts/check_migration_state.py` | This script checks whether the database migration state is up-to-date by comparing the current da… | `check_migration_state` |

---

See also: [Modules index](index.md) — every module in this run.
