# Module — `migrations/versions` (LLD)

The `migrations/versions` directory holds the ordered sequence of Alembic revision scripts that build and evolve the Integration Hub schema—core tables `ih_tenant_configs` and `agent_registry`—and seed them with environment-specific tenant and agent configuration. The baseline migration (0001) establishes the DDL; the second revision (0002) ingests JSON seed files with environment-variable placeholder expansion; later revisions apply surgical updates to Redis URLs, semantic cache thresholds (`distance_threshold`, `debug_top_k`), rerank model tuning, and agent-specific schemas for `codebuilder-009`, `deployer-010`, and `reverseeng`. Each script exports the standard Alembic public surface: `upgrade`, `downgrade`, `revision`, `down_revision`, `branch_labels`, and `depends_on`, consumed exclusively by the Alembic CLI rather than application code.

The module's zero fan-in and fan-out reflect its isolation—no application import paths reference these files; they live in a parallel execution context invoked by the migration toolchain. This is the expected topology for a migration bundle, but it means developers hunting for schema logic in the runtime codebase will find nothing: all DDL and DML live here. Collaborators are external (`alembic`, `sqlalchemy`) and the seed JSON files referenced by revision 0002, which couple the migration history to environment-specific configuration artifacts.

For the inventory of individual revision scripts and their commit-level detail, consult the **Codebase Guide** entry for `migrations/versions`.

_Domain hint: `Database schema migrations and configuration seeding for a multi-tenant Integration Hub / agent registry platform`_

## Responsibility

Contains the Alembic migration revision scripts that define and evolve the Integration Hub database schema. The baseline migration (0001) creates the core `ih_tenant_configs` and `agent_registry` tables with their indexes, while 0002 seeds them from environment-specific JSON seed files (with env-var placeholder expansion). Subsequent revisions incrementally patch seeded rows: adjusting Redis URLs per environment, tuning semantic cache/rerank/embedding configuration (distance_threshold, debug_top_k, rerank_top_k, rerank model), updating agent input/output schemas and HTTP timeouts for `codebuilder-009`, `deployer-010`, and `reverseeng`, and pruning the `qwen` model from `allowed_models`. The module is isolated in the dependency graph (no fan-in/fan-out) — it is executed by the Alembic CLI rather than imported by application code.

## At a glance

| Dimension | Value |
|---|---|
| Files | 9 |
| Public surface | 6 symbol(s) |
| Collaborators | 4 |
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
| `migrations/versions/0001_baseline_schema.py` | This is an Alembic database migration file that creates the baseline schema for the Integration H… | `upgrade`, `downgrade` |
| `migrations/versions/0002_seed_baseline_data.py` | This file is an Alembic migration that seeds baseline tenant and agent configuration data into th… | `upgrade`, `downgrade` |
| `migrations/versions/0287d6e5a1a1_update_redis_url_in_dev01.py` | Alembic migration script that updates Redis URLs in the ih_tenant_configs table based on tenant s… | `upgrade`, `downgrade` |
| `migrations/versions/6f4d9b2c1e10_update_semantic_rerank_and_embedding_config.py` | This Alembic migration file updates semantic cache embedding and rerank configuration in the ih_t… | `upgrade`, `downgrade` |
| `migrations/versions/aeaf145a9a65_update_input_and_output_schema_for_code_.py` | This migration file updates the input and output schemas for specific agents (codebuilder-009 and… | `upgrade`, `downgrade`, `revision`, … (+3) |
| `migrations/versions/b7a4c2d9e8f1_update_semantic_cache_tuning_config.py` | Alembic migration script that updates semantic cache tuning configuration (distance_threshold, de… | `upgrade`, `downgrade` |
| `migrations/versions/c3f8a1d2e9b4_update_reverseeng_input_schema_and_enable.py` | This is an Alembic database migration file that updates the 'reverseeng' agent's configuration in… | `upgrade`, `downgrade` |
| `migrations/versions/d9e4f7a6c8b2_update_semantic_rerank_model.py` | This migration file updates the LLM_SEMANTIC_RERANK_MODEL configuration in tenant llm_cache_confi… | `upgrade`, `downgrade` |
| `migrations/versions/e5b2a7f3d1c6_remove_qwen_from_allowed_models.py` | Alembic database migration file that removes the 'qwen' model from allowed_models in tenant confi… | `upgrade`, `downgrade` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/migrations__versions.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
