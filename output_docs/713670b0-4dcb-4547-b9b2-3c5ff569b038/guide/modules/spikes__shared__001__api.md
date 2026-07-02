# Module — `spikes/SHARED-001/api`

_Domain hint: `Multi-region data residency / tenant data access API`_

## Responsibility

Exposes the HTTP surface for the Multi-Region Data Residency spike as a FastAPI application. Defines request/response models and endpoints for fetching tenant data, retrieving tenant metadata, listing tenants per region, and testing cross-region access enforcement. It composes the region routing (`router.region_router`), regional data adapters (`regions.region_factory`), residency enforcement (`enforcement.region_enforcement`), and the global metadata store (`metadata.global_metadata`), pulling runtime settings from `config`.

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
- `router.region_router`
- `regions.region_factory`
- `enforcement.region_enforcement`
- `metadata.global_metadata`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/SHARED-001/api/__init__.py` | This is an empty package initializer file that marks the 'api' directory as a Python package, all… | — |
| `spikes/SHARED-001/api/main.py` | This file implements a FastAPI-based Multi-Region Data Residency API that routes tenant data requ… | `TenantDataRequest`, `TenantDataResponse`, `root`, … (+5) |

---

See also: [Modules index](index.md) — every module in this run.
