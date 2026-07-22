# Module — `spikes/SHARED-001/api`

_Domain hint: `Multi-region tenant data management with data residency / sovereignty enforcement`_

## Responsibility

Exposes the FastAPI HTTP layer for a multi-region tenant data platform, wiring together region routing, region-specific data stores, residency/enforcement checks, and global metadata lookups into REST endpoints. It composes services from sibling modules (`router.region_router`, `regions.region_factory`, `enforcement.region_enforcement`, `metadata.global_metadata`) and reads runtime settings from the shared `config` module (its sole graph-confirmed dependency) to serve tenant data routing, metadata retrieval, per-region tenant listings, and cross-region access-control tests.

## Public surface

- `app`
- `TenantDataRequest`
- `TenantDataResponse`
- `root`
- `get_tenant_data`
- `get_tenant_metadata`
- `get_tenants_in_region`
- `test_cross_region_access`

## Collaborators

- `config`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/SHARED-001/api/__init__.py` | This file serves as the package initializer for the 'api' module. It is currently empty, meaning… | — |
| `spikes/SHARED-001/api/main.py` | This file implements a FastAPI application that manages multi-region tenant data with data reside… | `TenantDataRequest`, `TenantDataResponse`, `root`, … (+5) |

---

See also: [Modules index](index.md) — every module in this run.
