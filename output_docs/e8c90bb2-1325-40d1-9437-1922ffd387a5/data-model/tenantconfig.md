# Entity — `TenantConfig`

_Source: `src/reinvention_ai_integration_hub/models/tenant_config.py:144` · Qualified name: `src/reinvention_ai_integration_hub/models/tenant_config.py::TenantConfig` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_TenantConfig plus 3 1-hop neighbour(s). Edge direction follows the relation cardinality detected by the diagram-agent._

```mermaid
erDiagram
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
  WorkflowAskModeConfig {
    boolean enabled
    string source_type
    string source_config
    string model
    int max_context_chars
  }
  AskModeConfig {
    boolean enabled
    string general_source
    string workflow_source
  }
  TenantConfig }o--|| LlmCacheConfig : llm_cache_config
  TenantConfig }o--|| WorkflowAskModeConfig : workflow_ask_mode_config
  TenantConfig }o--|| AskModeConfig : ask_mode_config
```

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `tenant_id` | `str` | yes | — | — | — |
| `tenant_name` | `str` | yes | — | — | — |
| `litellm_proxy_url` | `str` | yes | — | — | — |
| `litellm_api_key` | `Optional[str]` | yes | — | — | — |
| `semantic_cache_embedding_model` | `Optional[str]` | yes | — | — | — |
| `llm_cache_config` | `Optional[LlmCacheConfig]` | yes | — | — | [LlmCacheConfig](llmcacheconfig.md) (many → 1) |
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
| `mcp_server_urls` | `List[str]` | yes | — | — | — |
| `mcp_allowed_tools` | `List[str]` | yes | — | — | — |
| `enable_fallback_agent` | `bool` | yes | — | — | — |
| `fallback_agent_id` | `Optional[str]` | yes | — | — | — |
| `enable_secondary_agents` | `bool` | yes | — | — | — |
| `max_secondary_agents` | `int` | yes | — | — | — |
| `max_agentic_iterations` | `int` | yes | — | — | — |
| `agentic_mode_enabled` | `bool` | yes | — | — | — |
| `tools_requiring_approval` | `list[str]` | yes | — | — | — |
| `allowed_models` | `Optional[List[str]]` | yes | — | — | — |
| `workflow_ask_mode_config` | `Optional[WorkflowAskModeConfig]` | yes | — | — | [WorkflowAskModeConfig](workflowaskmodeconfig.md) (many → 1) |
| `ask_mode_config` | `Optional[AskModeConfig]` | yes | — | — | [AskModeConfig](askmodeconfig.md) (many → 1) |

## Outbound relations

- `llm_cache_config` → [LlmCacheConfig](llmcacheconfig.md) (many → 1) — `src/reinvention_ai_integration_hub/models/tenant_config.py`
- `workflow_ask_mode_config` → [WorkflowAskModeConfig](workflowaskmodeconfig.md) (many → 1) — `src/reinvention_ai_integration_hub/models/tenant_config.py`
- `ask_mode_config` → [AskModeConfig](askmodeconfig.md) (many → 1) — `src/reinvention_ai_integration_hub/models/tenant_config.py`

## Inbound relations

_No other entity in this codebase references this entity._

---

See also: [Data model index](index.md) — full ER diagram and entities table.
