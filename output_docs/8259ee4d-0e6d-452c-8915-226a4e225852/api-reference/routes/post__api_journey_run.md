# `POST` `/api/journey/run`

_Source: `spikes/HUB-002/rest-api/server.py:173` · Framework: `fastapi` · Handler: `spikes/HUB-002/rest-api/server.py::run_journey`_

**Execute a journey. Starts execution in background and returns immediately.**

Equivalent to MCP tool: journey.run
    
    Use /api/journey/status/{runId} to check progress.

**Tags:** `api`

## Request body

Type: `BackgroundTasks`

## Responses

| Status | Type | Description |
|---|---|---|
| `200` | [`RunResponse`](../../data-model/runresponse.md) | Successful response |
| `404` | — | Not found |
| `500` | — | Internal server error |

## Raised exceptions
- `HTTPException(404)`
- `HTTPException(500)`

---

See also: [Sequence flow](../../flows/post__api_journey_run.md) — call-graph walk from this handler with participant attribution.
