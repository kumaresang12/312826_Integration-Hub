# `GET` `/{journey_id}/context`

_Source: `src/execution_service/routers/context.py:94` · Framework: `fastapi` · Handler: `src/execution_service/routers/context.py::get_workflow_context`_

**Return the full workflow context for Workflow Ask Mode Q&A.**

Aggregates state, payload, and step results into one response so the
    caller can build a rich LLM context without multiple round-trips.

**Tags:** `context`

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

## Raised exceptions
- `HTTPException(404)`

---

See also: [Sequence flow](../../flows/get__journey_id_context.md) — call-graph walk from this handler with participant attribution.
