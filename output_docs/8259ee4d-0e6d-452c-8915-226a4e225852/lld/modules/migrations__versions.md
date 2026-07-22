# Module — `migrations/versions` (LLD)

The `migrations/versions` directory holds the Alembic revision scripts that define Integration Hub's schema evolution, from the baseline `0001_baseline_schema.py` (which creates `ih_tenant_configs` and `agent_registry`) through incremental updates for Redis URLs, semantic cache embedding/rerank/tuning configs, and agent input/output schemas. Each script exposes the standard Alembic public surface—`upgrade`, `downgrade`, `revision`, `down_revision`, `branch_labels`, and `depends_on`—but exhibits zero fan-in and zero fan-out: these modules are invoked exclusively by the Alembic CLI runner and import no application code. This isolation ensures that schema migrations remain decoupled from runtime logic, though it also means developers must manually verify that migration DDL stays synchronized with ORM model definitions declared elsewhere in the codebase.

The ten revision files include `0002_seed_baseline_data.py`, which populates tenant and agent rows from JSON seed files with environment variable expansion, and later scripts such as `6f4d9b2c1e10_update_semantic_rerank_and_embedding_config.py` that toggle `llm_cache_config` fields and `aeaf145a9a65_update_input_and_output_schema_for_code_.py` that adjust agent schemas and HTTP timeouts. Because the module declares no dependency or dependent modules, adding a new revision requires no collaborator updates, but also offers no compile-time guard against divergence from the application's domain models.

For a complete file listing and individual migration purposes, consult the **Codebase Guide** entry for `migrations/versions`.

_Domain hint: `Database schema management and seed data provisioning for a multi-tenant LLM integration hub (tenant configs, agent registry, semantic cache tuning)`_

## Responsibility

Contains the Alembic migration revision scripts that define the database schema evolution for Integration Hub. The baseline migration (0001) creates the foundational `ih_tenant_configs` and `agent_registry` tables with indexes, while (0002) seeds initial tenant and agent data from JSON seed files with environment variable expansion. Subsequent revisions apply incremental changes: updating Redis URLs, semantic cache embedding/rerank/tuning configs (`llm_cache_config`), reverse-engineering and codebuilder/deployer agent input/output schemas and HTTP timeouts, toggling agent enablement, updating semantic rerank models, and pruning the `qwen` entry from `allowed_models`. Each script exposes the standard Alembic `upgrade`/`downgrade` pair plus revision metadata and is isolated from the rest of the codebase (no fan-in/out), executed only by the Alembic runner.

## At a glance

| Dimension | Value |
|---|---|
| Files | 10 |
| Public surface | 6 symbol(s) |
| Collaborators | 0 |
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
| `migrations/versions/e5a1b3c7d9f2_update_reverseeng_output_schema.py` | This is an Alembic database migration file that updates the ReverseEng agent's runtime configurat… | `upgrade`, `downgrade` |
| `migrations/versions/e5b2a7f3d1c6_remove_qwen_from_allowed_models.py` | An Alembic database migration that removes (upgrade) or re-adds (downgrade) the 'qwen' model from… | `upgrade`, `downgrade` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/migrations__versions.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
