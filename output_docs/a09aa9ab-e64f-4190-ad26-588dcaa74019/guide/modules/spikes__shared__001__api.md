# Module — `spikes/SHARED-001/api`

_Domain hint: `Multi-region tenant data residency and access control (data sovereignty / regional isolation)`_

## Responsibility

Exposes a FastAPI HTTP service that provides multi-region, tenant-scoped data access. It composes internal components — `router.region_router` for region routing, `regions.region_factory` for regional data backends, `enforcement.region_enforcement` for cross-region access policy checks, and `metadata.global_metadata` for tenant metadata — into REST endpoints (tenant data, metadata, regional listings, and cross-region access testing), while pulling settings from the `config` module.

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
| `spikes/SHARED-001/api/__init__.py` | This file serves as the package initializer for the 'api' module. It is currently empty, which ty… | — |
| `spikes/SHARED-001/api/main.py` | This file implements a FastAPI service that provides multi-region tenant data access with region-… | `TenantDataRequest`, `TenantDataResponse`, `root`, … (+5) |

---

See also: [Modules index](index.md) — every module in this run.
