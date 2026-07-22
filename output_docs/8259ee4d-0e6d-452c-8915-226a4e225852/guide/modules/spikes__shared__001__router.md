# Module — `spikes/SHARED-001/router`

_Domain hint: `Multi-region multi-tenant request routing / infrastructure`_

## Responsibility

Provides tenant-to-region routing logic for a multi-region tenant management system, mapping tenant IDs to their corresponding AWS regions and validating routing configurations. It composes tenant/region configuration data from the `config` module to expose lookup and validation helpers used to route requests across regions.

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
| `spikes/SHARED-001/router/__init__.py` | This is an empty initialization file that marks the 'router' directory as a Python package, allow… | — |
| `spikes/SHARED-001/router/region_router.py` | This file implements tenant-to-region routing logic, providing functions to map tenant IDs to the… | `get_region_for_tenant`, `route_request`, `is_valid_region`, … (+1) |

---

See also: [Modules index](index.md) — every module in this run.
