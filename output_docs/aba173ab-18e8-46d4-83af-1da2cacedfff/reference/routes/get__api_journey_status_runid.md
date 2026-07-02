# `GET` `/api/journey/status/{runId}`

_Source: `spikes/HUB-002/rest-api/server.py:217` · Framework: `fastapi` · Handler: `spikes/HUB-002/rest-api/server.py::get_journey_status`_

**Get the current status of a journey run.**

Equivalent to MCP tool: journey.status
    
    Returns status, progress percentage, current step, and error information if failed.

**Tags:** `api`

## Parameters

| Name | In | Type | Required | Default | Description |
|---|---|---|---|---|---|
| `runId` | `path` | `str` | yes | — | — |

## Responses

| Status | Type | Description |
|---|---|---|
| `200` | [`StatusResponse`](../../data-model/statusresponse.md) | Successful response |
| `404` | — | Not found |

## Raised exceptions
- `HTTPException(404)`

---

See also: [Sequence flow](../../flows/get__api_journey_status_runid.md) — call-graph walk from this handler with participant attribution.
