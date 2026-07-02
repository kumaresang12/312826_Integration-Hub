# `GET` `/{journey_id}/stream`

_Source: `src/execution_service/routers/stream.py:26` · Framework: `fastapi` · Handler: `src/execution_service/routers/stream.py::stream_journey_events`_

**Connect to a real-time journey event stream (read-only observer).**

This endpoint does NOT start execution — it attaches to an already-running
    execution workflow and streams its events.

**Tags:** `stream`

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
| `200` | — | Successful response |
| `404` | — | Not found |
| `409` | — | Conflict |

## Raised exceptions
- `HTTPException(404)`
- `HTTPException(409)`

---

See also: [Sequence flow](../../flows/get__journey_id_stream.md) — call-graph walk from this handler with participant attribution.
