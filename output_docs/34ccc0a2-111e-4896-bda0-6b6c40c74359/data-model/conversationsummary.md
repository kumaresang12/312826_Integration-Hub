# Entity — `ConversationSummary`

_Source: `src/reinvention_ai_integration_hub/models/chat_completion.py:160` · Qualified name: `src/reinvention_ai_integration_hub/models/chat_completion.py::ConversationSummary` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_ConversationSummary plus 2 1-hop neighbour(s). Edge direction follows the relation cardinality detected by the diagram-agent._

```mermaid
erDiagram
  ConversationSummary {
    string summary
    string recent_messages
    string current_prompt
  }
  ConversationSummaryPrompt {
    string role
    string content
  }
  ChatCompletionRequest {
    string model
    string messages
    string temperature
    string top_p
    string n
    string stream
    string stop
    string max_tokens
  }
  ConversationSummary }o--|| ConversationSummaryPrompt : current_prompt
  ChatCompletionRequest }o--|| ConversationSummary : conversation_summary
```

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `summary` | `str` | yes | — | — | — |
| `recent_messages` | `list[dict]` | yes | — | — | — |
| `current_prompt` | `ConversationSummaryPrompt | None` | yes | — | — | [ConversationSummaryPrompt](conversationsummaryprompt.md) (many → 1) |

## Outbound relations

- `current_prompt` → [ConversationSummaryPrompt](conversationsummaryprompt.md) (many → 1) — `src/reinvention_ai_integration_hub/models/chat_completion.py`

## Inbound relations

- [ChatCompletionRequest](chatcompletionrequest.md) via `conversation_summary` (many → 1) — `src/reinvention_ai_integration_hub/models/chat_completion.py`

---

See also: [Data model index](index.md) — full ER diagram and entities table.
