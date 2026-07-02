# Entity — `ConversationSummaryPrompt`

_Source: `src/reinvention_ai_integration_hub/models/chat_completion.py:153` · Qualified name: `src/reinvention_ai_integration_hub/models/chat_completion.py::ConversationSummaryPrompt` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_ConversationSummaryPrompt plus 1 1-hop neighbour(s). Edge direction follows the relation cardinality detected by the diagram-agent._

```mermaid
erDiagram
  ConversationSummaryPrompt {
    string role
    string content
  }
  ConversationSummary {
    string summary
    string recent_messages
    string current_prompt
  }
  ConversationSummary }o--|| ConversationSummaryPrompt : current_prompt
```

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `role` | `str` | yes | — | — | — |
| `content` | `str` | yes | — | — | — |

## Outbound relations

_No outbound relations._

## Inbound relations

- [ConversationSummary](conversationsummary.md) via `current_prompt` (many → 1) — `src/reinvention_ai_integration_hub/models/chat_completion.py`

---

See also: [Data model index](index.md) — full ER diagram and entities table.
