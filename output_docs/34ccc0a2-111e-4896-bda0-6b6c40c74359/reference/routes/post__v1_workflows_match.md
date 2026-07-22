# `POST` `/v1/workflows/match`

_Source: `tests/agent_registry_app.py:364` · Framework: `fastapi` · Handler: `tests/agent_registry_app.py::match_workflow`_

**Match workflow steps to the best available agents using Hybrid LLM + A2A matching.**

This endpoint uses a two-stage approach:
    1. LLM infers required skills from workflow step descriptions
    2. A2A Client Agent scores agents using capability-based matching
    
    Returns matches with scores, matched skills, and justifications.

**Tags:** `v1`

## Parameters

| Name | In | Type | Required | Default | Description |
|---|---|---|---|---|---|
| `tenant_id` | `header` | `str` | yes | `Header(...` | — |

## Request body

Type: `List[Dict[str`

## Responses

| Status | Type | Description |
|---|---|---|
| `200` | `Dict[str` | Successful response |
| `400` | — | Bad request |
| `500` | — | Internal server error |

## Raised exceptions
- `HTTPException(400)`
- `HTTPException(500)`

---

See also: [Sequence flow](../../flows/post__v1_workflows_match.md) — call-graph walk from this handler with participant attribution.
