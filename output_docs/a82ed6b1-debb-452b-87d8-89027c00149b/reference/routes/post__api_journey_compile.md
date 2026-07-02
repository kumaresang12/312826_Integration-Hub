# `POST` `/api/journey/compile`

_Source: `spikes/HUB-002/rest-api/server.py:45` · Framework: `fastapi` · Handler: `spikes/HUB-002/rest-api/server.py::compile_journey`_

**Compile and validate a journey definition.**

Equivalent to MCP tool: journey.compile
    
    Returns a journeyId that can be used with /api/journey/run

**Tags:** `api`

## Request body

Type: [`JourneyDefinition`](../../data-model/journeydefinition.md)

| Field | Type | Required |
|---|---|---|
| `name` | `str` | no |
| `description` | `Optional[str]` | no |
| `steps` | `List[JourneyStep]` | no |
| `metadata` | `Optional[Dict[str, Any]]` | no |

## Responses

| Status | Type | Description |
|---|---|---|
| `200` | [`CompileResponse`](../../data-model/compileresponse.md) | Successful response |
| `400` | — | Bad request |
| `500` | — | Internal server error |

## Raised exceptions
- `HTTPException(400)`
- `HTTPException(500)`

---

See also: [Sequence flow](../../flows/post__api_journey_compile.md) — call-graph walk from this handler with participant attribution.
