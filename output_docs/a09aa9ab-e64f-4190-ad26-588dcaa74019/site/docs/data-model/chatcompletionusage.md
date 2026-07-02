# Entity — `ChatCompletionUsage`

_Source: `src/reinvention_ai_integration_hub/models/chat_completion.py:337` · Qualified name: `src/reinvention_ai_integration_hub/models/chat_completion.py::ChatCompletionUsage` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_ChatCompletionUsage plus 1 1-hop neighbour(s). Edge direction follows the relation cardinality detected by the diagram-agent._

```mermaid
erDiagram
  ChatCompletionUsage {
    int prompt_tokens
    int completion_tokens
    int total_tokens
  }
  ChatCompletionResponse {
    string id
    string object
    int created
    string model
    string choices
    string usage
    string agentic_metadata
  }
  ChatCompletionResponse }o--|| ChatCompletionUsage : usage
```

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `prompt_tokens` | `int` | yes | — | — | — |
| `completion_tokens` | `int` | yes | — | — | — |
| `total_tokens` | `int` | yes | — | — | — |

## Outbound relations

_No outbound relations._

## Inbound relations

- [ChatCompletionResponse](chatcompletionresponse.md) via `usage` (many → 1) — `src/reinvention_ai_integration_hub/models/chat_completion.py`

---

See also: [Data model index](index.md) — full ER diagram and entities table.
