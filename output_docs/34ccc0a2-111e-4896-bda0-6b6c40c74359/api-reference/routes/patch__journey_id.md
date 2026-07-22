# `PATCH` `/{journey_id}`

_Source: `src/execution_service/routers/journeys.py:164` · Framework: `fastapi` · Handler: `src/execution_service/routers/journeys.py::update_journey`_

**Update an existing journey workflow with a new payload.**

## Parameters

| Name | In | Type | Required | Default | Description |
|---|---|---|---|---|---|
| `journey_id` | `path` | `str` | yes | — | — |
| `tenant_id` | `header` | `str` | yes | `Header(...` | — |
| `trace_id` | `header` | `str | None` | no | `None` | — |
| `x_transaction_id` | `header` | `str | None` | no | `None` | — |
| `x_product_caller` | `header` | `str | None` | no | `None` | — |

## Request body

Type: [`UpdateJourneyRequest`](../../data-model/updatejourneyrequest.md)

| Field | Type | Required |
|---|---|---|
| `phases` | `list[dict[str, Any]]` | no |
| `metadata` | `dict[str, Any]` | no |

## Responses

| Status | Type | Description |
|---|---|---|
| `200` | [`UpdateJourneyResponse`](../../data-model/updatejourneyresponse.md) | Successful response |
| `404` | — | Not found |
| `409` | — | Conflict |

## Raised exceptions
- `HTTPException(404)`
- `HTTPException(409)`

---

See also: [Sequence flow](../../flows/patch__journey_id.md) — call-graph walk from this handler with participant attribution.
