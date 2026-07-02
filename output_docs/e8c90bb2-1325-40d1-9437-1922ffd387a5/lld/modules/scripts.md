# Module — `scripts` (LLD)

The `scripts` module sits at the operational periphery of the system, housing standalone tooling invoked directly by deployment pipelines or maintenance workflows rather than imported by application code. Its single public surface entry, `check_migration_state`, validates that the database's current Alembic revision matches the latest head in the migration scripts—a critical health check for continuous integration and production rollout gates. With zero fan-in and zero fan-out, this module is a leaf in the dependency graph, confirming it carries no internal application coupling and exists purely as an operational escape hatch.

The absence of dependent modules signals that `check_migration_state.py` is designed for CLI invocation, not library reuse. No collaborators appear in the substrate, meaning the script interacts directly with external systems—likely the database and Alembic's metadata store—without traversing application layers. This isolation pattern is typical for DevOps utilities where transitive dependencies would introduce fragility; the trade-off is that any schema assumptions baked into the script must be manually synchronized with changes elsewhere in the codebase.

For a complete file listing and additional context, refer to the **Codebase Guide** entry for `scripts`.

_Domain hint: `database migration tooling / devops`_

## Responsibility

Provides standalone operational/maintenance scripts for the project. Currently contains a single utility, `check_migration_state.py`, which validates that the database's current Alembic migration revision matches the latest head revision defined in the migration scripts, useful for deployment health checks and CI verification. The module is isolated in the dependency graph, indicating it is invoked directly (e.g., via CLI or CI) rather than imported by other application modules.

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
| `scripts/check_migration_state.py` | This file is a utility script that verifies database migration state consistency by checking if t… | `check_migration_state` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/scripts.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
