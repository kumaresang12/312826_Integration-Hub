# Module — `spikes/SHARED-001/api`

_Domain hint: `Multi-region tenant data residency and access control (data sovereignty / regional data isolation)`_

## Responsibility

Provides the HTTP entry point for the SHARED-001 spike: a FastAPI application exposing REST endpoints for multi-region tenant data access, metadata lookup, regional tenant listing, and cross-region access testing. It orchestrates request handling by composing regional routing, region-specific data stores, access enforcement, and global metadata services, pulling runtime settings from `config`.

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
| `spikes/SHARED-001/api/__init__.py` | This is an empty API package initializer file that serves as a marker to make the 'api' directory… | — |
| `spikes/SHARED-001/api/main.py` | This file implements a FastAPI-based REST API for multi-region tenant data management. It provide… | `app`, `TenantDataRequest`, `TenantDataResponse`, … (+5) |

---

See also: [Modules index](index.md) — every module in this run.
