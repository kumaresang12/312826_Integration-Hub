# `POST` `/store`

_Source: `spikes/SHARED-002/services/memory/main.py:25` · Framework: `fastapi` · Handler: `spikes/SHARED-002/services/memory/main.py::store_memory`_

**Tags:** `store`

## Request body

Type: [`StoreRequest`](../../data-model/storerequest.md)

| Field | Type | Required |
|---|---|---|
| `tenant_id` | `str` | yes |
| `action` | `str` | yes |
| `payload` | `Dict[str, Any]` | yes |

## Responses

| Status | Type | Description |
|---|---|---|
| `200` | — | Successful response |
