# `PUT` `/{journey_id}/steps/{step_id}/output`

_Source: `src/execution_service/routers/steps.py:65` · Framework: `fastapi` · Handler: `src/execution_service/routers/steps.py::update_step_output`_

**Update a completed step's output text.**

Allows editing a step's output between manual step executions so that
    subsequent steps receive the modified content as previous_results.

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

## Request body

Type: [`UpdateStepOutputRequest`](../../data-model/updatestepoutputrequest.md)

| Field | Type | Required |
|---|---|---|
| `output` | `str` | no |

## Responses

| Status | Type | Description |
|---|---|---|
| `200` | [`StepResultResponse`](../../data-model/stepresultresponse.md) | Successful response |
| `404` | — | Not found |
| `500` | — | Internal server error |

## Raised exceptions
- `HTTPException(404)`
- `HTTPException(500)`

---

See also: [Sequence flow](../../flows/put__journey_id_steps_step_id_output.md) — call-graph walk from this handler with participant attribution.
