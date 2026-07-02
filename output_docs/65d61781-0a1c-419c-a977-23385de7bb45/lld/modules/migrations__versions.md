# Module — `migrations/versions` (LLD)

The `migrations/versions` directory holds the ordered sequence of Alembic revision scripts that construct and evolve the Integration Hub's schema for tenant configuration and agent registry storage. Revision `0001_baseline_schema.py` creates the foundational `ih_tenant_configs` and `agent_registry` tables with supporting indexes, while `0002_seed_baseline_data.py` populates them from environment-scoped JSON seed files that resolve placeholders based on `APP_ENV`. Subsequent revisions incrementally patch tenant `llm_cache_config` (Redis endpoints, semantic rerank and embedding parameters, cache distance thresholds, rerank model selection) and agent runtime metadata in `agent_registry` (input/output schemas, timeout budgets, enabled flags for agents like `codebuilder-009` and `deployer-010`).

This module exhibits zero fan-in and zero fan-out because Alembic invokes its public surface—`upgrade`, `downgrade`, `revision`, `down_revision`, `branch_labels`, `depends_on`—through its own tooling rather than runtime Python imports. The collaborators (`alembic`, `sqlalchemy`, environment-scoped seed data JSON files) are resolved at migration execution time, isolating this package from the application's runtime dependency graph. Developers working with schema changes or seed-data evolution should treat these scripts as append-only history; renaming or reordering breaks Alembic's linear revision chain and complicates rollback paths in production.

For file-level detail and the full revision inventory, consult the **Codebase Guide** entry for `migrations/versions`, which enumerates all nine migration scripts and their individual schema or data transformations.

_Domain hint: `Database schema and seed-data lifecycle management for a multi-tenant Integration Hub / agent registry platform`_

## Responsibility

Contains the ordered Alembic migration revisions that build and evolve the Integration Hub's database schema and seed data. Revision 0001 creates the baseline tables `ih_tenant_configs` and `agent_registry` with indexes; 0002 seeds tenants and agents from environment-specific JSON seed files (resolving env-var placeholders based on `APP_ENV`). Subsequent revisions incrementally patch tenant `llm_cache_config` (Redis URLs, semantic rerank/embedding config, cache tuning thresholds, rerank model, removal of `qwen` from `allowed_models`) and agent runtime configurations in `agent_registry` (updating input/output schemas, timeouts, and enabled flags for agents like `codebuilder-009`, `deployer-010`, and the reverse-engineering agent). This module is an isolated migration package (no fan-in/fan-out in the graph) executed by Alembic tooling rather than imported at runtime.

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
| `migrations/versions/0001_baseline_schema.py` | This is an Alembic database migration file that establishes the baseline schema for the Integrati… | `upgrade`, `downgrade` |
| `migrations/versions/0002_seed_baseline_data.py` | This file is an Alembic database migration that seeds baseline tenant and agent data from JSON fi… | `upgrade`, `downgrade` |
| `migrations/versions/0287d6e5a1a1_update_redis_url_in_dev01.py` | An Alembic database migration script that updates Redis URLs in the llm_cache_config JSONB field… | `upgrade`, `downgrade` |
| `migrations/versions/6f4d9b2c1e10_update_semantic_rerank_and_embedding_config.py` | An Alembic database migration that updates the semantic embedding and rerank configuration in the… | `upgrade`, `downgrade` |
| `migrations/versions/aeaf145a9a65_update_input_and_output_schema_for_code_.py` | An Alembic database migration that updates input_schema and output_schema for codebuilder-009 and… | `upgrade`, `downgrade`, `revision`, … (+3) |
| `migrations/versions/b7a4c2d9e8f1_update_semantic_cache_tuning_config.py` | This Alembic migration file updates semantic cache tuning configuration parameters (distance_thre… | `upgrade`, `downgrade` |
| `migrations/versions/c3f8a1d2e9b4_update_reverseeng_input_schema_and_enable.py` | Alembic database migration that updates the reverse engineering agent's configuration in the agen… | `upgrade`, `downgrade` |
| `migrations/versions/d9e4f7a6c8b2_update_semantic_rerank_model.py` | Alembic migration script that updates the semantic rerank model configuration in tenant llm_cache… | `upgrade`, `downgrade` |
| `migrations/versions/e5b2a7f3d1c6_remove_qwen_from_allowed_models.py` | Alembic migration script that removes the 'qwen' model from allowed_models in tenant configuratio… | `upgrade`, `downgrade` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/migrations__versions.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
