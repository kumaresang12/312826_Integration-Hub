# Entity — `ContextBuilderConfig`

_Source: `src/reinvention_ai_integration_hub/models/context_builder.py:248` · Qualified name: `src/reinvention_ai_integration_hub/models/context_builder.py::ContextBuilderConfig` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_ContextBuilderConfig plus 4 1-hop neighbour(s). Edge direction follows the relation cardinality detected by the diagram-agent._

```mermaid
erDiagram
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
  RetrievalTriggers {
    boolean indicative_journey
    boolean context_gathering
    boolean refined_journey
    boolean replan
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
  ContextBuilderConfig }o--|| RetrievalTriggers : retrieval_triggers
  ContextBuilderConfig ||--o{ ContextSourceConfig : context_sources
  ContextBuilderConfig }o--|| ProjectContextConfig : project_context
  ContextBuilderConfig }o--|| ProjectContextConfig : chat_context
```

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `enabled` | `bool` | yes | — | — | — |
| `retrieval_strategy` | `RetrievalStrategy` | yes | — | — | — |
| `max_context_chars` | `int` | yes | — | — | — |
| `fallback_to_llm_only` | `bool` | yes | — | — | — |
| `retrieval_triggers` | `RetrievalTriggers` | yes | — | — | [RetrievalTriggers](retrievaltriggers.md) (many → 1) |
| `context_sources` | `list[ContextSourceConfig]` | yes | — | — | [ContextSourceConfig](contextsourceconfig.md) (1 → many) |
| `project_context` | `ProjectContextConfig` | yes | — | — | [ProjectContextConfig](projectcontextconfig.md) (many → 1) |
| `chat_context` | `ProjectContextConfig` | yes | — | — | [ProjectContextConfig](projectcontextconfig.md) (many → 1) |

## Outbound relations

- `retrieval_triggers` → [RetrievalTriggers](retrievaltriggers.md) (many → 1) — `src/reinvention_ai_integration_hub/models/context_builder.py`
- `context_sources` → [ContextSourceConfig](contextsourceconfig.md) (1 → many) — `src/reinvention_ai_integration_hub/models/context_builder.py`
- `project_context` → [ProjectContextConfig](projectcontextconfig.md) (many → 1) — `src/reinvention_ai_integration_hub/models/context_builder.py`
- `chat_context` → [ProjectContextConfig](projectcontextconfig.md) (many → 1) — `src/reinvention_ai_integration_hub/models/context_builder.py`

## Inbound relations

_No other entity in this codebase references this entity._

---

See also: [Data model index](index.md) — full ER diagram and entities table.
