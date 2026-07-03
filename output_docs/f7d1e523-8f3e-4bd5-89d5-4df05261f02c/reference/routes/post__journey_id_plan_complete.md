# `POST` `/{journey_id}/plan/complete`

_Source: `src/execution_service/routers/planning.py:305` · Framework: `fastapi` · Handler: `src/execution_service/routers/planning.py::complete_planning`_

**Mark planning as COMPLETE after all execution steps finish.**

**Tags:** `plan`

## Parameters

| Name | In | Type | Required | Default | Description |
|---|---|---|---|---|---|
| `journey_id` | `path` | `str` | yes | — | — |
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

See also: [Sequence flow](../../flows/post__journey_id_plan_complete.md) — call-graph walk from this handler with participant attribution.
