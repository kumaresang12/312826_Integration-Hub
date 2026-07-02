# `DELETE` `/{journey_id}`

_Source: `src/execution_service/routers/journeys.py:227` · Framework: `fastapi` · Handler: `src/execution_service/routers/journeys.py::cancel_journey`_

**Gracefully cancel a running journey execution.**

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
| `200` | [`CancelJourneyResponse`](../../data-model/canceljourneyresponse.md) | Successful response |
| `404` | — | Not found |

## Raised exceptions
- `HTTPException(404)`

---

See also: [Sequence flow](../../flows/delete__journey_id.md) — call-graph walk from this handler with participant attribution.
