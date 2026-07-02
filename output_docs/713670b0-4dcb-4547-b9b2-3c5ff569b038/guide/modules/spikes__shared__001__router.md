# Module — `spikes/SHARED-001/router`

_Domain hint: `Multi-region / multi-tenant request routing infrastructure`_

## Responsibility

Provides tenant-to-region routing logic for multi-region request dispatch, mapping tenant IDs to their designated geographic regions and validating region identifiers. Composes tenant/region mapping data sourced from the `config` module to implement lookup and reverse-lookup operations.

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
| `spikes/SHARED-001/router/__init__.py` | This file serves as the package initializer for the router module. It is currently empty, indicat… | — |
| `spikes/SHARED-001/router/region_router.py` | Provides routing logic to map tenant IDs to geographic regions and validate region identifiers. A… | `get_region_for_tenant`, `route_request`, `is_valid_region`, … (+1) |

---

See also: [Modules index](index.md) — every module in this run.
