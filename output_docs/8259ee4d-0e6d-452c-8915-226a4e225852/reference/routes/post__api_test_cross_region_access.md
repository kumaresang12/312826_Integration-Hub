# `POST` `/api/test/cross-region-access`

_Source: `spikes/SHARED-001/api/main.py:170` · Framework: `fastapi` · Handler: `spikes/SHARED-001/api/main.py::test_cross_region_access`_

**Test endpoint to attempt cross-region access (should fail).**

Args:
        request: Request with tenant_id and region
        
    Returns:
        Error response if cross-region access is attempted

**Tags:** `api`

## Request body

Type: [`TenantDataRequest`](../../data-model/tenantdatarequest.md)

| Field | Type | Required |
|---|---|---|
| `tenant_id` | `str` | yes |
| `region` | `Optional[str]` | no |

## Responses

| Status | Type | Description |
|---|---|---|
| `200` | — | Successful response |
| `400` | — | Bad request |
| `500` | — | Internal server error |

## Raised exceptions
- `HTTPException(400)`
- `HTTPException(500)`

---

See also: [Sequence flow](../../flows/post__api_test_cross_region_access.md) — call-graph walk from this handler with participant attribution.
