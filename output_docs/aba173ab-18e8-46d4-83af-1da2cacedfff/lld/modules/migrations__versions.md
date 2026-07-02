# Module — `migrations/versions` (LLD)

The `migrations/versions` directory holds Alembic revision scripts that evolve the Integration Hub's schema for `ih_tenant_configs` and `agent_registry` tables. Each script exports the standard Alembic public surface—`upgrade`, `downgrade`, `revision`, `down_revision`, `branch_labels`, `depends_on`—ensuring the CLI can traverse the migration graph bidirectionally. The baseline migration (`0001_baseline_schema.py`) establishes the foundational tables, followed by `0002_seed_baseline_data.py` which populates tenant configurations and agent registry entries from JSON seed files with environment variable resolution. Subsequent revisions (`0287d6e5a1a1_update_redis_url_in_dev01.py`, `6f4d9b2c1e10_update_semantic_rerank_and_embedding_config.py`, `aeaf145a9a65_update_input_and_output_schema_for_code_.py`, `b7a4c2d9e8f1_update_semantic_cache_tuning_config.py`) incrementally adjust tenant settings (Redis URLs, semantic rerank/embedding models, cache tuning thresholds like `distance_threshold` and `rerank_top_k`) and agent schemas (input/output structures for `codebuilder-009`, `deployer-010`, the reverse engineering agent, plus HTTP timeout and enabled flags).

This module exhibits zero fan-in and zero fan-out—it sits isolated in the dependency graph because the Alembic CLI invokes it externally rather than through application imports. The collaborators (`alembic`, `sqlalchemy`, and the seed data JSON files) are consumed at migration-execution time, not via Python import edges visible to static analysis. For the full file listing and per-script details, consult the Codebase Guide entry for `migrations/versions`.

_Domain hint: `Database schema migrations and seed data management for a multi-tenant Integration Hub (tenant configuration and agent registry)`_

## Responsibility

Contains Alembic database migration scripts for the Integration Hub, defining the schema evolution and data seeding for core tables `ih_tenant_configs` and `agent_registry`. The baseline migration (`0001`) creates the foundational tables, followed by data seeding (`0002`) from JSON seed files with environment variable resolution, and subsequent revision scripts that incrementally update tenant configuration values (Redis URLs, semantic rerank/embedding models, semantic cache tuning parameters like `distance_threshold`, `debug_top_k`, `rerank_top_k`) and agent registry entries (input/output schemas for `codebuilder-009`, `deployer-010`, and the reverse engineering agent, along with HTTP timeout and enabled status). Each migration provides both `upgrade` and `downgrade` paths. The module is isolated in the dependency graph, invoked externally by the Alembic CLI rather than imported by application code.

## At a glance

| Dimension | Value |
|---|---|
| Files | 8 |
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
| `migrations/versions/0001_baseline_schema.py` | This migration file defines the baseline database schema for the Integration Hub, creating fundam… | `upgrade`, `downgrade` |
| `migrations/versions/0002_seed_baseline_data.py` | Alembic migration script that seeds baseline data (tenant configurations and agent registries) in… | `upgrade`, `downgrade` |
| `migrations/versions/0287d6e5a1a1_update_redis_url_in_dev01.py` | An Alembic database migration that updates Redis URL configuration in tenant configs for a specif… | `upgrade`, `downgrade` |
| `migrations/versions/6f4d9b2c1e10_update_semantic_rerank_and_embedding_config.py` | An Alembic database migration script that updates semantic rerank and embedding configuration set… | `upgrade`, `downgrade` |
| `migrations/versions/aeaf145a9a65_update_input_and_output_schema_for_code_.py` | An Alembic database migration that updates the input_schema and output_schema for specific agents… | `upgrade`, `downgrade` |
| `migrations/versions/b7a4c2d9e8f1_update_semantic_cache_tuning_config.py` | Alembic migration that updates semantic cache tuning configuration values (distance_threshold, de… | `upgrade`, `downgrade`, `revision`, … (+3) |
| `migrations/versions/c3f8a1d2e9b4_update_reverseeng_input_schema_and_enable.py` | An Alembic database migration script that updates the reverse engineering agent's configuration,… | `upgrade`, `downgrade` |
| `migrations/versions/d9e4f7a6c8b2_update_semantic_rerank_model.py` | This is an Alembic database migration file that updates the LLM_SEMANTIC_RERANK_MODEL configurati… | `upgrade`, `downgrade` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/migrations__versions.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
