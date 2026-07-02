# Module — `migrations/versions`

_Domain hint: `Database schema and seed-data migrations for a multi-tenant Integration Hub / agent registry platform`_

## Responsibility

Contains the Alembic migration version scripts that define and evolve the Integration Hub database schema over time. The baseline migration (`0001`) creates the core `ih_tenant_configs` and `agent_registry` tables, `0002` seeds them from environment-specific JSON seed files (with env-var placeholder resolution), and subsequent revisions incrementally adjust tenant configurations (Redis URLs, semantic cache/rerank/embedding settings, cache tuning thresholds, allowed model lists) and agent registry entries (input/output schemas, timeouts, enabled flags for agents like `codebuilder-009`, `deployer-010`, and ReverseEng). Each script exports `upgrade`/`downgrade` for forward and reverse application. The module is isolated in the import graph — it is executed by the Alembic CLI/runtime rather than imported by application code.

## Public surface

- `upgrade`
- `downgrade`
- `revision`
- `down_revision`

## Collaborators

- `alembic`
- `sqlalchemy`
- `tenant and agent seed JSON files`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `migrations/versions/0001_baseline_schema.py` | This file is an Alembic migration script that creates the baseline database schema for the Integr… | `upgrade`, `downgrade` |
| `migrations/versions/0002_seed_baseline_data.py` | This migration file seeds baseline data (tenant configurations and agents) into the database from… | `upgrade`, `downgrade`, `revision`, … (+1) |
| `migrations/versions/0287d6e5a1a1_update_redis_url_in_dev01.py` | An Alembic database migration file that updates Redis URLs in tenant configurations for the dev01… | `upgrade`, `downgrade` |
| `migrations/versions/6f4d9b2c1e10_update_semantic_rerank_and_embedding_config.py` | This file is an Alembic database migration that updates tenant configurations to add or remove se… | `upgrade`, `downgrade` |
| `migrations/versions/aeaf145a9a65_update_input_and_output_schema_for_code_.py` | This is an Alembic database migration file that updates the input_schema and output_schema fields… | `upgrade`, `downgrade` |
| `migrations/versions/b7a4c2d9e8f1_update_semantic_cache_tuning_config.py` | This is an Alembic database migration file that updates semantic cache tuning configuration param… | `upgrade`, `downgrade` |
| `migrations/versions/c3f8a1d2e9b4_update_reverseeng_input_schema_and_enable.py` | Alembic database migration file that updates the ReverseEng agent's input/output schemas, HTTP ti… | `upgrade`, `downgrade` |
| `migrations/versions/d9e4f7a6c8b2_update_semantic_rerank_model.py` | Database migration script that updates the semantic rerank model configuration for tenants, readi… | `upgrade`, `downgrade` |
| `migrations/versions/e5b2a7f3d1c6_remove_qwen_from_allowed_models.py` | Alembic migration file that removes the 'qwen' model from the allowed_models configuration for al… | `upgrade`, `downgrade` |

---

See also: [Modules index](index.md) — every module in this run.
