# Module — `scripts` (LLD)

The `scripts` module sits at zero fan-in and zero fan-out, marking it as a pure leaf in the dependency graph—its single export `check_migration_state` is never imported by application code. This isolation is intentional: `check_migration_state.py` operates as a standalone CLI utility for verifying database schema alignment, querying the `alembic_version` table and comparing the current head against Alembic's script directory to surface migration drift during CI or deployment gates.

With no collaborators and no dependent modules, the script carries its own database connection logic and Alembic introspection inline, avoiding entanglement with the service layer. This zero-coupling design keeps operational tooling decoupled from runtime application paths, ensuring the check can run in environments where the full application stack may not be initialized. The trade-off is that schema-specific logic resides outside the main codebase's abstraction boundaries, which can lead to duplication if similar introspection is needed elsewhere.

For a complete file listing and line-level breakdown of `check_migration_state.py`, see the **Codebase Guide** entry for `scripts`.

_Domain hint: `database migration tooling / DevOps`_

## Responsibility

Provides standalone operational scripts for the project. Currently contains a single utility, `check_migration_state.py`, which verifies whether the database schema is aligned with the latest Alembic migration head by querying the `alembic_version` table and comparing against the Alembic script directory's head revision. The module is isolated in the dependency graph, indicating these scripts are invoked directly (e.g., via CLI or CI) rather than imported by other application code.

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
| `scripts/check_migration_state.py` | This script checks whether the database migration state is up-to-date by comparing the current da… | `check_migration_state` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/scripts.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
