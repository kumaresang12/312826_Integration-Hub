# Entity — `AskModeConfig`

_Source: `src/reinvention_ai_integration_hub/models/tenant_config.py:9` · Qualified name: `src/reinvention_ai_integration_hub/models/tenant_config.py::AskModeConfig` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_AskModeConfig plus 1 1-hop neighbour(s). Edge direction follows the relation cardinality detected by the diagram-agent._

```mermaid
erDiagram
  AskModeConfig {
    boolean enabled
    string general_source
    string workflow_source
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
  TenantConfig }o--|| AskModeConfig : ask_mode_config
```

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `enabled` | `bool` | yes | — | — | — |
| `general_source` | `str` | yes | — | — | — |
| `workflow_source` | `str` | yes | — | — | — |

## Outbound relations

_No outbound relations._

## Inbound relations

- [TenantConfig](tenantconfig.md) via `ask_mode_config` (many → 1) — `src/reinvention_ai_integration_hub/models/tenant_config.py`

---

See also: [Data model index](index.md) — full ER diagram and entities table.
