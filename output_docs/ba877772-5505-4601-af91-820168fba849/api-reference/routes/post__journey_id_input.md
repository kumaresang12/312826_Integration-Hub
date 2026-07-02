# `POST` `/{journey_id}/input`

_Source: `src/execution_service/routers/input.py:24` · Framework: `fastapi` · Handler: `src/execution_service/routers/input.py::send_journey_input`_

**Send input/approval to a running journey execution.**

Supports resume and pause signals for HITL workflows.
    The signal is forwarded to the execution workflow as a step approval
    or HITL tool response depending on the payload content.

**Tags:** `input`

## Parameters

| Name | In | Type | Required | Default | Description |
|---|---|---|---|---|---|
| `journey_id` | `path` | `str` | yes | — | — |
| `tenant_id` | `header` | `str` | yes | `Header(...` | — |
| `trace_id` | `header` | `str | None` | no | `None` | — |
| `x_transaction_id` | `header` | `str | None` | no | `None` | — |
| `x_product_caller` | `header` | `str | None` | no | `None` | — |

## Request body

Type: [`SendJourneyInputRequest`](../../data-model/sendjourneyinputrequest.md)

| Field | Type | Required |
|---|---|---|
| `signal` | `str` | no |
| `step_id` | `str | None` | no |
| `comment` | `str | None` | no |
| `payload` | `dict[str, Any] | None` | no |

## Responses

| Status | Type | Description |
|---|---|---|
| `200` | [`SendInputResponse`](../../data-model/sendinputresponse.md) | Successful response |
| `400` | — | Bad request |
| `404` | — | Not found |
| `409` | — | Conflict |
| `500` | — | Internal server error |

## Raised exceptions
- `HTTPException(400)`
- `HTTPException(404)`
- `HTTPException(409)`
- `HTTPException(500)`

---

See also: [Sequence flow](../../flows/post__journey_id_input.md) — call-graph walk from this handler with participant attribution.
