# Entity — `EvaluationResult`

_Source: `src/reinvention_ai_integration_hub/models/evaluation.py:33` · Qualified name: `src/reinvention_ai_integration_hub/models/evaluation.py::EvaluationResult` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_EvaluationResult plus 2 1-hop neighbour(s). Edge direction follows the relation cardinality detected by the diagram-agent._

```mermaid
erDiagram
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
  FaithfulnessResult {
    float score
    string reasoning
    string verdict
  }
  AccuracyResult {
    float score
    string reasoning
    string issues
  }
  EvaluationResult }o--|| FaithfulnessResult : faithfulness
  EvaluationResult }o--|| AccuracyResult : accuracy
```

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `chat_id` | `str` | no | — | — | — |
| `phase` | `EvaluationPhase` | no | — | — | — |
| `status` | `EvaluationStatus` | yes | — | — | — |
| `faithfulness` | `Optional[FaithfulnessResult]` | yes | — | — | [FaithfulnessResult](faithfulnessresult.md) (many → 1) |
| `accuracy` | `Optional[AccuracyResult]` | yes | — | — | [AccuracyResult](accuracyresult.md) (many → 1) |
| `created_at` | `datetime` | yes | — | — | — |
| `completed_at` | `Optional[datetime]` | yes | — | — | — |
| `error` | `Optional[str]` | yes | — | — | — |

## Outbound relations

- `faithfulness` → [FaithfulnessResult](faithfulnessresult.md) (many → 1) — `src/reinvention_ai_integration_hub/models/evaluation.py`
- `accuracy` → [AccuracyResult](accuracyresult.md) (many → 1) — `src/reinvention_ai_integration_hub/models/evaluation.py`

## Inbound relations

_No other entity in this codebase references this entity._

## Used by routes

API endpoints whose request or response schema references this entity (detected from `RouteDetail.request_body.ref_entity` / `RouteResponse.ref_entity`).

| Method | Path | Where | Source |
|---|---|---|---|
| `GET` | [/{chat_id}](../api-reference/routes/get__chat_id.md) | response 200 | `src/reinvention_ai_integration_hub/routers/evaluation.py:15` |

---

See also: [Data model index](index.md) — full ER diagram and entities table.
