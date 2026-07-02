# Module — `migrations/versions` (LLD)

The `migrations/versions` directory holds the ordered sequence of Alembic database revisions that evolve the Integration Hub schema and seed data over time. It exposes the standard Alembic public surface—`upgrade`, `downgrade`, `revision`, `down_revision`, `branch_labels`, and `depends_on`—across eight revision scripts, beginning with `0001_baseline_schema.py` (which creates `ih_tenant_configs` and `agent_registry` tables) and `0002_seed_baseline_data.py` (which hydrates those tables from environment-specific JSON with variable substitution). Subsequent revisions apply targeted adjustments: `0287d6e5a1a1_update_redis_url_in_dev01.py` refreshes Redis connection strings, `b7a4c2d9e8f1_update_semantic_cache_tuning_config.py` tunes distance thresholds and top_k parameters, `6f4d9b2c1e10_update_semantic_rerank_and_embedding_config.py` switches model identifiers, and `aeaf145a9a65_update_input_and_output_schema_for_code_.py` revises agent schema definitions and enablement flags.

This module sits completely isolated in the dependency graph—both fan-in and fan-out are zero—because it collaborates only with `alembic` and `sqlalchemy` at migration execution time, never imported by application code. The Alembic CLI invokes these revisions during deploy or rollback workflows, making this a pure data-plane artifact rather than a runtime dependency. That isolation simplifies reasoning about schema evolution: changes here propagate exclusively through the database, not through Python import chains.

For the complete file listing and per-revision drill-down, see the **Codebase Guide** entry for `migrations/versions`.

_Domain hint: `Database schema and seed-data migrations for a multi-tenant Integration Hub / agent registry platform`_

## Responsibility

Contains the ordered set of Alembic migration revisions for the Integration Hub database. The baseline migration (`0001_baseline_schema`) creates the core `ih_tenant_configs` and `agent_registry` tables, followed by `0002_seed_baseline_data` which loads tenant and agent seed data from environment-specific JSON files with environment-variable substitution. Subsequent revisions apply incremental, targeted updates: refreshing Redis URLs, tuning semantic cache parameters (distance thresholds, top_k, timeouts), switching semantic rerank/embedding models, and revising input/output schemas plus enablement flags for specific agents (codebuilder-009, deployer-010, reverse engineering). Each revision implements bidirectional `upgrade`/`downgrade` handlers. This module is isolated in the dependency graph — it is executed by the Alembic CLI/runtime rather than imported by application code.

## At a glance

| Dimension | Value |
|---|---|
| Files | 8 |
| Public surface | 6 symbol(s) |
| Collaborators | 2 |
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
| `migrations/versions/0001_baseline_schema.py` | This is an Alembic database migration file that creates the baseline schema for the Integration H… | `upgrade`, `downgrade`, `revision`, … (+3) |
| `migrations/versions/0002_seed_baseline_data.py` | This migration file seeds baseline data (tenant configurations and agent registry entries) into t… | `upgrade`, `downgrade` |
| `migrations/versions/0287d6e5a1a1_update_redis_url_in_dev01.py` | An Alembic database migration that updates Redis URLs in tenant configurations by reading from en… | `upgrade`, `downgrade` |
| `migrations/versions/6f4d9b2c1e10_update_semantic_rerank_and_embedding_config.py` | Alembic database migration that updates tenant configurations to add or remove semantic cache emb… | `upgrade`, `downgrade` |
| `migrations/versions/aeaf145a9a65_update_input_and_output_schema_for_code_.py` | Alembic database migration file that updates the input_schema and output_schema for codebuilder-0… | `upgrade`, `downgrade` |
| `migrations/versions/b7a4c2d9e8f1_update_semantic_cache_tuning_config.py` | Alembic database migration that updates semantic cache tuning configuration values (distance_thre… | `upgrade`, `downgrade` |
| `migrations/versions/c3f8a1d2e9b4_update_reverseeng_input_schema_and_enable.py` | An Alembic database migration file that updates the reverse engineering agent's input/output sche… | `upgrade`, `downgrade` |
| `migrations/versions/d9e4f7a6c8b2_update_semantic_rerank_model.py` | An Alembic database migration file that updates the LLM_SEMANTIC_RERANK_MODEL configuration in te… | `upgrade`, `downgrade` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/migrations__versions.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
