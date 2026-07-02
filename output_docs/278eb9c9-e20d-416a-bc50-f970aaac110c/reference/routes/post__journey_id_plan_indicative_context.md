# `POST` `/{journey_id}/plan/indicative-context`

_Source: `src/execution_service/routers/planning.py:262` · Framework: `fastapi` · Handler: `src/execution_service/routers/planning.py::set_indicative_context`_

**Persist indicative journey metadata in workflow state for retrieval decisions.**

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
| `400` | — | Bad request |
| `404` | — | Not found |
| `500` | — | Internal server error |

## Raised exceptions
- `HTTPException(400)`
- `HTTPException(404)`
- `HTTPException(500)`

---

See also: [Sequence flow](../../flows/post__journey_id_plan_indicative_context.md) — call-graph walk from this handler with participant attribution.
