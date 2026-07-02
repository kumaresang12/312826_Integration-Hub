# Entity — `FaithfulnessResult`

_Source: `src/reinvention_ai_integration_hub/models/evaluation.py:21` · Qualified name: `src/reinvention_ai_integration_hub/models/evaluation.py::FaithfulnessResult` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_FaithfulnessResult plus 1 1-hop neighbour(s). Edge direction follows the relation cardinality detected by the diagram-agent._

```mermaid
erDiagram
  FaithfulnessResult {
    float score
    string reasoning
    string verdict
  }
  EvaluationResult {
    string chat_id
    string phase
    string status
    string faithfulness
    string accuracy
    date created_at
    string completed_at
    string error
  }
  EvaluationResult }o--|| FaithfulnessResult : faithfulness
```

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `score` | `float` | yes | — | — | — |
| `reasoning` | `str` | yes | — | — | — |
| `verdict` | `str` | yes | — | — | — |

## Outbound relations

_No outbound relations._

## Inbound relations

- [EvaluationResult](evaluationresult.md) via `faithfulness` (many → 1) — `src/reinvention_ai_integration_hub/models/evaluation.py`

---

See also: [Data model index](index.md) — full ER diagram and entities table.
