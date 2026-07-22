# Entity — `LlmCacheConfig`

_Source: `src/reinvention_ai_integration_hub/models/tenant_config.py:66` · Qualified name: `src/reinvention_ai_integration_hub/models/tenant_config.py::LlmCacheConfig` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_LlmCacheConfig plus 1 1-hop neighbour(s). Edge direction follows the relation cardinality detected by the diagram-agent._

```mermaid
erDiagram
  LlmCacheConfig {
    string semantic_cache_embedding_model
    string LOG_LEVEL
    string LLM_CACHE_ENABLED
    string LLM_SEMANTIC_CACHE_ENABLED
    string LLM_SEMANTIC_CACHE_INDEX
    string LLM_SEMANTIC_CACHE_DISTANCE_THRESHOLD
    string LLM_SEMANTIC_CACHE_MIN_TEXT_LEN
    string LLM_SEMANTIC_DEBUG_TOP_K
  }
  TenantConfig {
    string tenant_id
    string tenant_name
    string litellm_proxy_url
    string litellm_api_key
    string semantic_cache_embedding_model
    string llm_cache_config
    string LOG_LEVEL
    string LLM_CACHE_ENABLED
  }
  TenantConfig }o--|| LlmCacheConfig : llm_cache_config
```

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `semantic_cache_embedding_model` | `Optional[str]` | yes | — | — | — |
| `LOG_LEVEL` | `Optional[str]` | yes | — | — | — |
| `LLM_CACHE_ENABLED` | `Optional[bool]` | yes | — | — | — |
| `LLM_SEMANTIC_CACHE_ENABLED` | `Optional[bool]` | yes | — | — | — |
| `LLM_SEMANTIC_CACHE_INDEX` | `Optional[str]` | yes | — | — | — |
| `LLM_SEMANTIC_CACHE_DISTANCE_THRESHOLD` | `Optional[float]` | yes | — | — | — |
| `LLM_SEMANTIC_CACHE_MIN_TEXT_LEN` | `Optional[int]` | yes | — | — | — |
| `LLM_SEMANTIC_DEBUG_TOP_K` | `Optional[int]` | yes | — | — | — |
| `LLM_SEMANTIC_EMBEDDING_TIMEOUT_SECONDS` | `Optional[int]` | yes | — | — | — |
| `LLM_CACHE_TTL_SECONDS` | `Optional[int]` | yes | — | — | — |
| `REDIS_URL` | `Optional[str]` | yes | — | — | — |
| `LLM_CACHE_KEY_PREFIX` | `Optional[str]` | yes | — | — | — |
| `LLM_SEMANTIC_EMBEDDING_DIMS` | `Optional[int]` | yes | — | — | — |
| `LLM_SEMANTIC_EMBEDDING_MAX_CHARS` | `Optional[int]` | yes | — | — | — |
| `LLM_SEMANTIC_RERANK_ENABLED` | `Optional[bool]` | yes | — | — | — |
| `LLM_SEMANTIC_RERANK_MODEL` | `Optional[str]` | yes | — | — | — |
| `LLM_SEMANTIC_RERANK_TOP_K` | `Optional[int]` | yes | — | — | — |
| `LLM_SEMANTIC_RERANK_TIMEOUT_SECONDS` | `Optional[int]` | yes | — | — | — |

## Outbound relations

_No outbound relations._

## Inbound relations

- [TenantConfig](tenantconfig.md) via `llm_cache_config` (many → 1) — `src/reinvention_ai_integration_hub/models/tenant_config.py`

---

See also: [Data model index](index.md) — full ER diagram and entities table.
