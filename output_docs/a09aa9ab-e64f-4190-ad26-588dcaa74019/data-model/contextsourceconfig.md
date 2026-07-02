# Entity — `ContextSourceConfig`

_Source: `src/reinvention_ai_integration_hub/models/context_builder.py:122` · Qualified name: `src/reinvention_ai_integration_hub/models/context_builder.py::ContextSourceConfig` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_ContextSourceConfig plus 2 1-hop neighbour(s). Edge direction follows the relation cardinality detected by the diagram-agent._

```mermaid
erDiagram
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
  ContextSourceConfig }o--|| EnterpriseMemorySourceConfig : enterprise_memory
  ContextBuilderConfig ||--o{ ContextSourceConfig : context_sources
```

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `name` | `str` | yes | — | — | — |
| `enabled` | `bool` | yes | — | — | — |
| `ask_mode` | `bool` | yes | — | — | — |
| `priority` | `int` | yes | — | — | — |
| `applicable_phases` | `list[JourneyPhase]` | yes | — | — | — |
| `requires_synthesis` | `bool` | yes | — | — | — |
| `skill` | `str | None` | yes | — | — | — |
| `event_source` | `str | None` | yes | — | — | — |
| `enterprise_memory` | `EnterpriseMemorySourceConfig` | no | — | — | [EnterpriseMemorySourceConfig](enterprisememorysourceconfig.md) (many → 1) |

## Outbound relations

- `enterprise_memory` → [EnterpriseMemorySourceConfig](enterprisememorysourceconfig.md) (many → 1) — `src/reinvention_ai_integration_hub/models/context_builder.py`

## Inbound relations

- [ContextBuilderConfig](contextbuilderconfig.md) via `context_sources` (1 → many) — `src/reinvention_ai_integration_hub/models/context_builder.py`

---

See also: [Data model index](index.md) — full ER diagram and entities table.
