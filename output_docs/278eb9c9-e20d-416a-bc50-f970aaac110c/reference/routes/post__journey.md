# `POST` `/journey`

_Source: `spikes/SHARED-002/services/hub/main.py:25` · Framework: `fastapi` · Handler: `spikes/SHARED-002/services/hub/main.py::run_journey`_

**Sample end-to-end journey:**

Hub -> Memory -> Response

**Tags:** `journey`

## Request body

Type: [`JourneyRequest`](../../data-model/journeyrequest.md)

| Field | Type | Required |
|---|---|---|
| `tenant_id` | `str` | yes |
| `action` | `str` | yes |
| `payload` | `dict` | yes |

## Responses

| Status | Type | Description |
|---|---|---|
| `200` | — | Successful response |
| `500` | — | Internal server error |

## Raised exceptions
- `HTTPException(500)`

---

See also: [Sequence flow](../../flows/post__journey.md) — call-graph walk from this handler with participant attribution.
