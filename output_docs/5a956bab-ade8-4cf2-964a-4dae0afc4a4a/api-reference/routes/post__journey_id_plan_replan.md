# `POST` `/{journey_id}/plan/replan`

_Source: `src/execution_service/routers/planning.py:169` · Framework: `fastapi` · Handler: `src/execution_service/routers/planning.py::reject_for_replan`_

**Reject plan with clarification notes — revert to THINKING.**

Body (all optional):
      pending_questions_xml: str
      clarification_answers: str
      clarification_round: int
      notes: str

**Tags:** `plan`

## Parameters

| Name | In | Type | Required | Default | Description |
|---|---|---|---|---|---|
| `journey_id` | `path` | `str` | yes | — | — |
| `body` | `query` | `dict[str` | yes | — | — |
| `tenant_id` | `header` | `str` | yes | `Header(...` | — |
| `trace_id` | `header` | `str | None` | no | `None` | — |
| `x_transaction_id` | `header` | `str | None` | no | `None` | — |
| `x_product_caller` | `header` | `str | None` | no | `None` | — |

## Responses

| Status | Type | Description |
|---|---|---|
| `200` | `dict[str, Any]` | Successful response |
| `404` | — | Not found |
| `500` | — | Internal server error |

## Raised exceptions
- `HTTPException(404)`
- `HTTPException(500)`

---

See also: [Sequence flow](../../flows/post__journey_id_plan_replan.md) — call-graph walk from this handler with participant attribution.
