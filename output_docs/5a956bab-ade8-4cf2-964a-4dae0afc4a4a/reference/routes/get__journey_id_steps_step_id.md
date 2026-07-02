# `GET` `/{journey_id}/steps/{step_id}`

_Source: `src/execution_service/routers/steps.py:20` · Framework: `fastapi` · Handler: `src/execution_service/routers/steps.py::get_step_result`_

**Get result and execution details for a specific step.**

**Tags:** `steps`

## Parameters

| Name | In | Type | Required | Default | Description |
|---|---|---|---|---|---|
| `journey_id` | `path` | `str` | yes | — | — |
| `step_id` | `path` | `str` | yes | — | — |
| `tenant_id` | `header` | `str` | yes | `Header(...` | — |
| `trace_id` | `header` | `str | None` | no | `None` | — |
| `x_transaction_id` | `header` | `str | None` | no | `None` | — |
| `x_product_caller` | `header` | `str | None` | no | `None` | — |

## Responses

| Status | Type | Description |
|---|---|---|
| `200` | [`StepResultResponse`](../../data-model/stepresultresponse.md) | Successful response |
| `404` | — | Not found |

## Raised exceptions
- `HTTPException(404)`

---

See also: [Sequence flow](../../flows/get__journey_id_steps_step_id.md) — call-graph walk from this handler with participant attribution.
