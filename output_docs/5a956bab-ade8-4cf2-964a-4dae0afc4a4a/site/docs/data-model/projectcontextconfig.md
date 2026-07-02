# Entity — `ProjectContextConfig`

_Source: `src/reinvention_ai_integration_hub/models/context_builder.py:229` · Qualified name: `src/reinvention_ai_integration_hub/models/context_builder.py::ProjectContextConfig` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_ProjectContextConfig plus 3 1-hop neighbour(s). Edge direction follows the relation cardinality detected by the diagram-agent._

```mermaid
erDiagram
  ProjectContextConfig {
    boolean enabled
    string enterprise_memory
  }
  EnterpriseMemorySourceConfig {
    string base_url
    string tenant_id
    string classification_context
    string language
    string auth_audience
    int similarity_percentage
    int chunk_limit
    int timeout
  }
  ContextBuilderConfig {
    boolean enabled
    string retrieval_strategy
    int max_context_chars
    boolean fallback_to_llm_only
    string retrieval_triggers
    string context_sources
    string project_context
    string chat_context
  }
  ProjectContextConfig }o--|| EnterpriseMemorySourceConfig : enterprise_memory
  ContextBuilderConfig }o--|| ProjectContextConfig : chat_context
  ContextBuilderConfig }o--|| ProjectContextConfig : project_context
```

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `enabled` | `bool` | yes | — | — | — |
| `enterprise_memory` | `EnterpriseMemorySourceConfig` | yes | — | — | [EnterpriseMemorySourceConfig](enterprisememorysourceconfig.md) (many → 1) |

## Outbound relations

- `enterprise_memory` → [EnterpriseMemorySourceConfig](enterprisememorysourceconfig.md) (many → 1) — `src/reinvention_ai_integration_hub/models/context_builder.py`

## Inbound relations

- [ContextBuilderConfig](contextbuilderconfig.md) via `chat_context` (many → 1) — `src/reinvention_ai_integration_hub/models/context_builder.py`
- [ContextBuilderConfig](contextbuilderconfig.md) via `project_context` (many → 1) — `src/reinvention_ai_integration_hub/models/context_builder.py`

---

See also: [Data model index](index.md) — full ER diagram and entities table.
