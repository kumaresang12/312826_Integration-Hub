# Module — `spikes/SHARED-001/router`

_Domain hint: `multi-tenant request routing / regional data residency`_

## Responsibility

Provides region-based routing for multi-tenant requests, mapping tenants to their designated regions and dispatching requests accordingly. Depends on `config` to source tenant/region mappings and related settings.

## Public surface

- `get_region_for_tenant`
- `route_request`
- `is_valid_region`
- `get_all_tenants_for_region`

## Collaborators

- `config`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/SHARED-001/router/__init__.py` | This file serves as the package initializer for the router module. It marks the router directory… | — |
| `spikes/SHARED-001/router/region_router.py` | This file implements region-based routing for multi-tenant requests by mapping tenants to regions… | `get_region_for_tenant`, `route_request`, `is_valid_region`, … (+1) |

---

See also: [Modules index](index.md) — every module in this run.
