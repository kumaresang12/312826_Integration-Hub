# Entity — `RetrievalTriggers`

_Source: `src/reinvention_ai_integration_hub/models/context_builder.py:192` · Qualified name: `src/reinvention_ai_integration_hub/models/context_builder.py::RetrievalTriggers` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_RetrievalTriggers plus 1 1-hop neighbour(s). Edge direction follows the relation cardinality detected by the diagram-agent._

```mermaid
erDiagram
  RetrievalTriggers {
    boolean indicative_journey
    boolean context_gathering
    boolean refined_journey
    boolean replan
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
  ContextBuilderConfig }o--|| RetrievalTriggers : retrieval_triggers
```

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `indicative_journey` | `bool` | yes | — | — | — |
| `context_gathering` | `bool` | yes | — | — | — |
| `refined_journey` | `bool` | yes | — | — | — |
| `replan` | `bool` | yes | — | — | — |

## Outbound relations

_No outbound relations._

## Inbound relations

- [ContextBuilderConfig](contextbuilderconfig.md) via `retrieval_triggers` (many → 1) — `src/reinvention_ai_integration_hub/models/context_builder.py`

---

See also: [Data model index](index.md) — full ER diagram and entities table.
