# `GET` `/{journey_id}/payload`

_Source: `src/execution_service/routers/journeys.py:132` · Framework: `fastapi` · Handler: `src/execution_service/routers/journeys.py::get_journey_payload`_

**Retrieve the workflow payload persisted via Create Journey or Update Journey.**

**Tags:** `payload`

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
| `200` | [`JourneyPayloadResponse`](../../data-model/journeypayloadresponse.md) | Successful response |
| `404` | — | Not found |

## Raised exceptions
- `HTTPException(404)`

---

See also: [Sequence flow](../../flows/get__journey_id_payload.md) — call-graph walk from this handler with participant attribution.
