# `GET` `/api/region/{region}/tenants`

_Source: `spikes/SHARED-001/api/main.py:141` · Framework: `fastapi` · Handler: `spikes/SHARED-001/api/main.py::get_tenants_in_region`_

**Get all tenants in a specific region.**

Args:
        region: The region identifier
        
    Returns:
        List of tenant IDs in that region

**Tags:** `api`

## Parameters

| Name | In | Type | Required | Default | Description |
|---|---|---|---|---|---|
| `region` | `path` | `str` | yes | — | — |

## Responses

| Status | Type | Description |
|---|---|---|
| `200` | — | Successful response |
| `404` | — | Not found |

## Raised exceptions
- `HTTPException(404)`

---

See also: [Sequence flow](../../flows/get__api_region_region_tenants.md) — call-graph walk from this handler with participant attribution.
