# Entity — `_TenantCacheSettings`

_Source: `src/reinvention_ai_integration_hub/services/redis_llm_cache_service.py:47` · Qualified name: `src/reinvention_ai_integration_hub/services/redis_llm_cache_service.py::_TenantCacheSettings` · Persistence: transient (🧱)_

**Annotations:** `dataclass`

## Focused diagram

_No relations to render — this entity has no typed relations to other entities in the codebase, and no other entity references it. See the fields table below for its standalone shape._

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `enabled` | `bool` | no | — | — | — |
| `default_ttl_seconds` | `int` | no | — | — | — |
| `key_prefix` | `str` | no | — | — | — |
| `redis_url` | `str` | no | — | — | — |
| `semantic_enabled` | `bool` | no | — | — | — |
| `semantic_distance_threshold` | `float` | no | — | — | — |
| `semantic_min_text_len` | `int` | no | — | — | — |
| `semantic_index_name` | `str` | no | — | — | — |
| `embedding_timeout_seconds` | `int` | no | — | — | — |
| `embedding_dims` | `int | None` | yes | — | — | — |
| `embedding_max_input_chars` | `int` | no | — | — | — |
| `semantic_debug_top_k` | `int` | no | — | — | — |
| `semantic_rerank_enabled` | `bool` | no | — | — | — |
| `semantic_rerank_model` | `str` | no | — | — | — |
| `semantic_rerank_top_k` | `int` | no | — | — | — |
| `semantic_rerank_timeout_seconds` | `int` | no | — | — | — |

## Outbound relations

_No outbound relations._

## Inbound relations

_No other entity in this codebase references this entity._

---

See also: [Data model index](index.md) — full ER diagram and entities table.
