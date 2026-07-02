# Entity — `WorkflowAskModeConfig`

_Source: `src/reinvention_ai_integration_hub/models/tenant_config.py:29` · Qualified name: `src/reinvention_ai_integration_hub/models/tenant_config.py::WorkflowAskModeConfig` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_WorkflowAskModeConfig plus 1 1-hop neighbour(s). Edge direction follows the relation cardinality detected by the diagram-agent._

```mermaid
erDiagram
  WorkflowAskModeConfig {
    boolean enabled
    string source_type
    string source_config
    string model
    int max_context_chars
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
  TenantConfig }o--|| WorkflowAskModeConfig : workflow_ask_mode_config
```

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `enabled` | `bool` | yes | — | — | — |
| `source_type` | `str` | yes | — | — | — |
| `source_config` | `dict[str, Any]` | yes | — | — | — |
| `model` | `Optional[str]` | yes | — | — | — |
| `max_context_chars` | `int` | yes | — | — | — |

## Outbound relations

_No outbound relations._

## Inbound relations

- [TenantConfig](tenantconfig.md) via `workflow_ask_mode_config` (many → 1) — `src/reinvention_ai_integration_hub/models/tenant_config.py`

---

See also: [Data model index](index.md) — full ER diagram and entities table.
