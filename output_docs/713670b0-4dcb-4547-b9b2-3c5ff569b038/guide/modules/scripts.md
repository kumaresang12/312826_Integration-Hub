# Module — `scripts`

_Domain hint: `Database migration tooling / DevOps`_

## Responsibility

Provides operational scripts for the project; currently contains a single utility `check_migration_state.py` that validates whether the database's current Alembic migration revision matches the expected head revision, loading environment variables and using SQLAlchemy plus Alembic's config and script APIs to perform the comparison. The module is isolated in the dependency graph, indicating it is intended for standalone execution (e.g., CI checks or deployment gating) rather than being imported by other modules.

## Public surface

- `check_migration_state`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `scripts/check_migration_state.py` | This script verifies that the database migration state is synchronized with Alembic's head revisi… | `check_migration_state` |

---

See also: [Modules index](index.md) — every module in this run.
