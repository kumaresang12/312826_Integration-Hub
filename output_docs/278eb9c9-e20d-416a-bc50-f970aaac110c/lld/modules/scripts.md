# Module — `scripts` (LLD)

The `scripts` module sits outside the main application dependency graph, offering a single operational utility for deployment pipelines: `check_migration_state`, exported from `check_migration_state.py`. With zero fan-in and zero fan-out, this module represents a leaf node designed for direct execution rather than composition—its collaborators (`alembic`, `sqlalchemy`, `dotenv`) are imported solely to connect to the database and verify that the applied Alembic revision matches the expected head, returning a non-zero exit code on schema drift. This isolation is intentional: no other module depends on `scripts`, and `scripts` depends on no internal modules, ensuring it can be invoked in CI or pre-deployment health checks without triggering application bootstrap logic.

The public surface exposes only `check_migration_state`, reinforcing the narrow operational focus. Because this module stands alone in the dependency graph, changes here won't ripple through the codebase, but the coupling to Alembic's internal revision-tracking APIs means upstream schema changes or migration tooling upgrades will require coordination. The lack of fan-in also signals that this is not a shared utility layer—any future operational scripts should be evaluated for whether they belong here or merit a distinct entry point to avoid conceptual drift.

For the files implementing these responsibilities and the detailed breakdown of what `check_migration_state.py` contains, see the Codebase Guide entry for this module.

_Domain hint: `database migration / deployment tooling`_

## Responsibility

Provides operational scripts for the project; currently contains a standalone CLI utility (`check_migration_state.py`) that connects to the database and compares the applied Alembic revision against the expected head revision, exiting with an error if the schema is out of date. The module is isolated in the dependency graph, meaning it is not imported by other application code and is intended to be executed directly (e.g., in CI or deployment health checks).

## At a glance

| Dimension | Value |
|---|---|
| Files | 1 |
| Public surface | 1 symbol(s) |
| Collaborators | 3 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `check_migration_state`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `scripts/check_migration_state.py` | This file provides a command-line script to verify that the database migration state is up-to-dat… | `check_migration_state` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/scripts.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
