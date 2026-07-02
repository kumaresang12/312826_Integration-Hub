# Module — `migrations/versions`

_Domain hint: `Database schema and seed-data migrations for a multi-tenant Integration Hub / agent registry platform`_

## Responsibility

Contains the ordered set of Alembic migration revisions for the Integration Hub database. The baseline migration (`0001_baseline_schema`) creates the core `ih_tenant_configs` and `agent_registry` tables, followed by `0002_seed_baseline_data` which loads tenant and agent seed data from environment-specific JSON files with environment-variable substitution. Subsequent revisions apply incremental, targeted updates: refreshing Redis URLs, tuning semantic cache parameters (distance thresholds, top_k, timeouts), switching semantic rerank/embedding models, and revising input/output schemas plus enablement flags for specific agents (codebuilder-009, deployer-010, reverse engineering). Each revision implements bidirectional `upgrade`/`downgrade` handlers. This module is isolated in the dependency graph — it is executed by the Alembic CLI/runtime rather than imported by application code.

## Public surface

- `upgrade`
- `downgrade`
- `revision`
- `down_revision`
- `branch_labels`
- `depends_on`

## Collaborators

- `alembic`
- `sqlalchemy`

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

See also: [Modules index](index.md) — every module in this run.
