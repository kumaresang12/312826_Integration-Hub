# `GET` `/{chat_id}`

_Source: `src/reinvention_ai_integration_hub/routers/evaluation.py:15` · Framework: `fastapi` · Handler: `src/reinvention_ai_integration_hub/routers/evaluation.py::get_evaluation`_

**Poll for evaluation results for a given chat session.**

Returns:
    - 200 with status="pending" while scores are being computed.
    - 200 with status="complete" and both scores once done.
    - 200 with status="failed" and an error message if evaluation failed.
    - 404 if no evaluation has been triggered for this chat_id.

## Parameters

| Name | In | Type | Required | Default | Description |
|---|---|---|---|---|---|
| `chat_id` | `path` | `str` | yes | — | — |

## Responses

| Status | Type | Description |
|---|---|---|
| `200` | [`EvaluationResult`](../../data-model/evaluationresult.md) | Successful response |
| `404` | — | Not found |

## Raised exceptions
- `HTTPException(404)`

---

See also: [Sequence flow](../../flows/get__chat_id.md) — call-graph walk from this handler with participant attribution.
