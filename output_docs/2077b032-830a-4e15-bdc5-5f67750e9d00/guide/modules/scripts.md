# Module — `scripts`

_Domain hint: `database migration tooling / devops`_

## Responsibility

Provides standalone operational/maintenance scripts for the project. Currently contains a single utility, `check_migration_state.py`, which validates that the database's current Alembic migration revision matches the latest head revision defined in the migration scripts, useful for deployment health checks and CI verification. The module is isolated in the dependency graph, indicating it is invoked directly (e.g., via CLI or CI) rather than imported by other application modules.

## Public surface

- `check_migration_state`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `scripts/check_migration_state.py` | This file is a utility script that verifies database migration state consistency by checking if t… | `check_migration_state` |

---

See also: [Modules index](index.md) — every module in this run.
