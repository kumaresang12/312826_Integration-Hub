# `GET` `/api/tenant/{tenant_id}/metadata`

_Source: `spikes/SHARED-001/api/main.py:115` · Framework: `fastapi` · Handler: `spikes/SHARED-001/api/main.py::get_tenant_metadata`_

**Get tenant metadata (accessible from any region).**

Args:
        tenant_id: The tenant identifier
        
    Returns:
        Tenant metadata from global metadata store

**Tags:** `api`

## Parameters

| Name | In | Type | Required | Default | Description |
|---|---|---|---|---|---|
| `tenant_id` | `path` | `str` | yes | — | — |

## Responses

| Status | Type | Description |
|---|---|---|
| `200` | — | Successful response |
| `404` | — | Not found |

## Raised exceptions
- `HTTPException(404)`

---

See also: [Sequence flow](../../flows/get__api_tenant_tenant_id_metadata.md) — call-graph walk from this handler with participant attribution.
