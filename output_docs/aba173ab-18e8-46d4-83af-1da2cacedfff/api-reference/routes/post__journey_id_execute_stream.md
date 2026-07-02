# `POST` `/{journey_id}/execute/stream`

_Source: `src/execution_service/routers/execute.py:177` · Framework: `fastapi` · Handler: `src/execution_service/routers/execute.py::execute_journey_stream`_

**Execute a journey with real-time SSE event streaming.**

Supports:
    - Full execution (empty body)
    - Phase-filtered (phase_ids)
    - Step-filtered (step_ids)

**Tags:** `execute`

## Parameters

| Name | In | Type | Required | Default | Description |
|---|---|---|---|---|---|
| `journey_id` | `path` | `str` | yes | — | — |
| `tenant_id` | `header` | `str` | yes | `Header(...` | — |
| `trace_id` | `header` | `str | None` | no | `None` | — |
| `x_transaction_id` | `header` | `str | None` | no | `None` | — |
| `x_product_caller` | `header` | `str | None` | no | `None` | — |

## Request body

Type: [`ExecuteJourneyRequest`](../../data-model/executejourneyrequest.md)

| Field | Type | Required |
|---|---|---|
| `phase_ids` | `list[str] | None` | no |
| `step_ids` | `list[str] | None` | no |
| `presigned_urls` | `list[str] | None` | no |
| `conversation_summary` | `str | None` | no |

## Responses

| Status | Type | Description |
|---|---|---|
| `200` | — | Successful response |
| `404` | — | Not found |
| `409` | — | Conflict |

## Raised exceptions
- `HTTPException(404)`
- `HTTPException(409)`

---

See also: [Sequence flow](../../flows/post__journey_id_execute_stream.md) — call-graph walk from this handler with participant attribution.
