# `GET` `/api/tenant/{tenant_id}/data`

_Source: `spikes/SHARED-001/api/main.py:47` · Framework: `fastapi` · Handler: `spikes/SHARED-001/api/main.py::get_tenant_data`_

**Get tenant data - automatically routed to correct region.**

Args:
        tenant_id: The tenant identifier
        region: Optional region override (for testing)
        
    Returns:
        Tenant data from the correct region

**Tags:** `api`

## Parameters

| Name | In | Type | Required | Default | Description |
|---|---|---|---|---|---|
| `tenant_id` | `path` | `str` | yes | — | — |

## Request body

Type: `Optional[str]`

## Responses

| Status | Type | Description |
|---|---|---|
| `200` | [`TenantDataResponse`](../../data-model/tenantdataresponse.md) | Successful response |
| `403` | — | Forbidden |
| `404` | — | Not found |
| `500` | — | Internal server error |

## Raised exceptions
- `HTTPException(403)`
- `HTTPException(404)`
- `HTTPException(500)`

---

See also: [Sequence flow](../../flows/get__api_tenant_tenant_id_data.md) — call-graph walk from this handler with participant attribution.
