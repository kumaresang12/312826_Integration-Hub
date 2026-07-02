# Module — `scripts` (LLD)

The `scripts` module sits at the periphery of the dependency graph with zero fan-in and zero fan-out, establishing its role as a collection of standalone operational utilities rather than a library consumed by application code. Its single public surface symbol, `check_migration_state`, lives in `check_migration_state.py` and encapsulates the logic to compare the database's current Alembic revision against the repository head—loading environment variables, instantiating SQLAlchemy connections, and invoking Alembic's config and script APIs. This isolation is by design: the module targets CI pipelines and deployment gates where migration drift must be caught before release, not runtime invocation by the application itself.

Because `scripts` declares no collaborators and no dependent modules, it remains a leaf in both directions—unusual for most modules but appropriate for DevOps tooling. The domain hint ("Database migration tooling / DevOps") reinforces that this is infrastructure code, and the lack of degraded files or collaborators suggests a clean, self-contained implementation. Engineers looking to extend pre-deployment checks or add similar standalone utilities should follow this pattern of zero coupling to application layers.

For a complete file listing and deeper context on `check_migration_state.py`, consult the Codebase Guide entry for `scripts`.

_Domain hint: `Database migration tooling / DevOps`_

## Responsibility

Provides operational scripts for the project; currently contains a single utility `check_migration_state.py` that validates whether the database's current Alembic migration revision matches the expected head revision, loading environment variables and using SQLAlchemy plus Alembic's config and script APIs to perform the comparison. The module is isolated in the dependency graph, indicating it is intended for standalone execution (e.g., CI checks or deployment gating) rather than being imported by other modules.

## At a glance

| Dimension | Value |
|---|---|
| Files | 1 |
| Public surface | 1 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `check_migration_state`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `scripts/check_migration_state.py` | This script verifies that the database migration state is synchronized with Alembic's head revisi… | `check_migration_state` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/scripts.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
