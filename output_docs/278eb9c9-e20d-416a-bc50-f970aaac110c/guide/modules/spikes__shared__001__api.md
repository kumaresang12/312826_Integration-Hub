# Module — `spikes/SHARED-001/api`

_Domain hint: `Multi-region tenant data isolation and access control (data residency / SaaS multi-tenancy)`_

## Responsibility

Provides the HTTP API surface for the SHARED-001 spike, exposing a FastAPI application (`app`) with endpoints to fetch tenant data, metadata, list tenants per region, and validate cross-region access controls. It composes the regional routing (`router.region_router`), regional store factory (`regions.region_factory`), access enforcement (`enforcement.region_enforcement`), and global metadata lookups (`metadata.global_metadata`) into a cohesive multi-region tenant data service, drawing runtime settings from the `config` module.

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
| `spikes/SHARED-001/api/__init__.py` | This is an empty package initializer file that marks the 'api' directory as a Python package. It… | — |
| `spikes/SHARED-001/api/main.py` | This file implements a FastAPI application that provides tenant data management APIs with multi-r… | `app`, `TenantDataRequest`, `TenantDataResponse`, … (+5) |

---

See also: [Modules index](index.md) — every module in this run.
