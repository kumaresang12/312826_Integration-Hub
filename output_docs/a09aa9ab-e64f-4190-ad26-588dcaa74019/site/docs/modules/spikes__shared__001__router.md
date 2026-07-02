# Module — `spikes/SHARED-001/router`

_Domain hint: `Multi-tenant geographic request routing / data residency`_

## Responsibility

Provides region-based request routing for a multi-tenant, geographically-distributed system. It maintains and queries tenant-to-region mappings so incoming tenant requests can be dispatched to the correct geographic region, using tenant configuration data sourced from the `config` module.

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
| `spikes/SHARED-001/router/__init__.py` | This is an empty initialization file for the router package. It serves to mark the router directo… | — |
| `spikes/SHARED-001/router/region_router.py` | This file is responsible for routing tenant requests to the correct geographic region. It manages… | `get_region_for_tenant`, `route_request`, `is_valid_region`, … (+1) |

---

See also: [Modules index](index.md) — every module in this run.
