# Module — `migrations/versions` (LLD)

The `migrations/versions` directory implements the Alembic revision chain that defines and evolves the Integration Hub's database schema and seed data for multi-tenant LLM configuration. The baseline migration (`0001_baseline_schema.py`) establishes `ih_tenant_configs` and `agent_registry` tables with their indexes, while `0002_seed_baseline_data.py` populates them from JSON seed files with environment-variable placeholder expansion. Subsequent revisions—ranging from Redis URL updates to semantic cache tuning thresholds and agent schema amendments for `codebuilder-009`, `deployer-010`, and the reverse-engineering agent—demonstrate the incremental evolution pattern typical of production schema management.

This module exhibits zero fan-in and zero fan-out because Alembic migrations are never imported by application code; they form a standalone execution artifact invoked exclusively by the Alembic CLI. The public surface (`upgrade`, `downgrade`, `revision`, `down_revision`, `branch_labels`, `depends_on`) is the standard contract Alembic expects from each revision file, ensuring the migration engine can traverse the dependency graph and apply or roll back changes. The module's three collaborators—`alembic`, `sqlalchemy`, and the seed data JSON files—are consumed within the `upgrade` and `downgrade` functions to execute DDL and DML operations against the target database.

For the file-by-file breakdown of all nine migration revisions and their ordering constraints, consult the **Codebase Guide** entry for `migrations/versions`.

_Domain hint: `Database schema and seed-data migrations for a multi-tenant LLM Integration Hub`_

## Responsibility

Contains the Alembic migration revision chain for the Integration Hub database. The baseline migration (`0001`) creates the core `ih_tenant_configs` and `agent_registry` tables with their indexes, and `0002` seeds them from JSON seed files with environment-variable placeholder expansion. Subsequent revisions incrementally evolve tenant configuration (Redis URL, `llm_cache_config` semantic cache/rerank/embedding settings, semantic cache tuning thresholds, allowed_models pruning) and agent registry entries (input/output schemas and HTTP timeout/enabled flags for `codebuilder-009`, `deployer-010`, and the reverse-engineering agent). This module is graph-isolated and is executed by the Alembic CLI rather than imported by application code.

## At a glance

| Dimension | Value |
|---|---|
| Files | 9 |
| Public surface | 6 symbol(s) |
| Collaborators | 3 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `upgrade`
- `downgrade`
- `revision`
- `down_revision`
- `branch_labels`
- `depends_on`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `migrations/versions/0001_baseline_schema.py` | This migration file establishes the baseline database schema for Integration Hub, creating core t… | `upgrade`, `downgrade` |
| `migrations/versions/0002_seed_baseline_data.py` | This migration file (0002_seed_baseline_data) seeds baseline data for tenant configurations and a… | `upgrade`, `downgrade`, `revision`, … (+3) |
| `migrations/versions/0287d6e5a1a1_update_redis_url_in_dev01.py` | An Alembic database migration that updates Redis URL configuration in the ih_tenant_configs table… | `upgrade`, `downgrade`, `revision`, … (+3) |
| `migrations/versions/6f4d9b2c1e10_update_semantic_rerank_and_embedding_config.py` | Alembic migration that updates tenant configuration by adding or removing semantic cache embeddin… | `upgrade`, `downgrade` |
| `migrations/versions/aeaf145a9a65_update_input_and_output_schema_for_code_.py` | This is an Alembic database migration file that updates the input_schema and output_schema for sp… | `upgrade`, `downgrade`, `revision`, … (+3) |
| `migrations/versions/b7a4c2d9e8f1_update_semantic_cache_tuning_config.py` | An Alembic database migration that updates semantic cache tuning configuration values (distance_t… | `upgrade`, `downgrade`, `revision`, … (+3) |
| `migrations/versions/c3f8a1d2e9b4_update_reverseeng_input_schema_and_enable.py` | This is an Alembic database migration file that updates the reverse-engineering agent's input/out… | `upgrade`, `downgrade` |
| `migrations/versions/d9e4f7a6c8b2_update_semantic_rerank_model.py` | Database migration script that updates the LLM_SEMANTIC_RERANK_MODEL configuration value in llm_c… | `upgrade`, `downgrade` |
| `migrations/versions/e5b2a7f3d1c6_remove_qwen_from_allowed_models.py` | An Alembic database migration that removes (upgrade) or re-adds (downgrade) the 'qwen' model from… | `upgrade`, `downgrade` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/migrations__versions.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
