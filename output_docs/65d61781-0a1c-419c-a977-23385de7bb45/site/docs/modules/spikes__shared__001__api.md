# Module — `spikes/SHARED-001/api`

_Domain hint: `Multi-region tenant data residency / regional data governance`_

## Responsibility

Provides the FastAPI-based HTTP entrypoint for the SHARED-001 spike on multi-region tenant data residency. It exposes REST endpoints (`get_tenant_data`, `get_tenant_metadata`, `get_tenants_in_region`, `test_cross_region_access`) that route tenant requests to the correct regional data store while enforcing residency rules, composing the `router.region_router`, `regions.region_factory`, `enforcement.region_enforcement`, and `metadata.global_metadata` components and reading settings from `config`.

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
| `spikes/SHARED-001/api/__init__.py` | This is an empty initialization file that marks the 'api' directory as a Python package, allowing… | — |
| `spikes/SHARED-001/api/main.py` | This file implements a FastAPI-based REST API service that manages multi-region tenant data with… | `app`, `TenantDataRequest`, `TenantDataResponse`, … (+5) |

---

See also: [Modules index](index.md) — every module in this run.
