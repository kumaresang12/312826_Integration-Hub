# Entity — `EnterpriseMemorySourceConfig`

_Source: `src/reinvention_ai_integration_hub/models/context_builder.py:65` · Qualified name: `src/reinvention_ai_integration_hub/models/context_builder.py::EnterpriseMemorySourceConfig` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_EnterpriseMemorySourceConfig plus 2 1-hop neighbour(s). Edge direction follows the relation cardinality detected by the diagram-agent._

```mermaid
erDiagram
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
  ContextSourceConfig {
    string name
    boolean enabled
    boolean ask_mode
    int priority
    string applicable_phases
    boolean requires_synthesis
    string skill
    string event_source
  }
  ProjectContextConfig {
    boolean enabled
    string enterprise_memory
  }
  ContextSourceConfig }o--|| EnterpriseMemorySourceConfig : enterprise_memory
  ProjectContextConfig }o--|| EnterpriseMemorySourceConfig : enterprise_memory
```

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `base_url` | `str` | yes | — | — | — |
| `tenant_id` | `str` | yes | — | — | — |
| `classification_context` | `str` | yes | — | — | — |
| `language` | `str` | yes | — | — | — |
| `auth_audience` | `str` | yes | — | — | — |
| `similarity_percentage` | `int` | yes | — | — | — |
| `chunk_limit` | `int` | yes | — | — | — |
| `timeout` | `int` | yes | — | — | — |
| `method_one_retrieval` | `bool` | yes | — | — | — |
| `arc_retrieval` | `bool` | yes | — | — | — |

## Outbound relations

_No outbound relations._

## Inbound relations

- [ContextSourceConfig](contextsourceconfig.md) via `enterprise_memory` (many → 1) — `src/reinvention_ai_integration_hub/models/context_builder.py`
- [ProjectContextConfig](projectcontextconfig.md) via `enterprise_memory` (many → 1) — `src/reinvention_ai_integration_hub/models/context_builder.py`

---

See also: [Data model index](index.md) — full ER diagram and entities table.
