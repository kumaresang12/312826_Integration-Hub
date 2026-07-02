# Module — `spikes/SHARED-001/api` (LLD)

The `spikes/SHARED-001/api` module serves as the composition root for the SHARED-001 spike, exposing a FastAPI application (`app`) that handles HTTP requests for multi-region tenant data access and enforcement. Its eight-symbol public surface includes four route handlers—`get_tenant_data`, `get_tenant_metadata`, `get_tenants_in_region`, and `test_cross_region_access`—plus request/response DTOs and the ASGI root callable. With fan-in of zero, no other module in the codebase depends on this entry point, which is consistent with its role as the outermost layer; its fan-out of one reflects the direct dependency on `config` for runtime settings, while the five collaborators (`router.region_router`, `regions.region_factory`, `enforcement.region_enforcement`, `metadata.global_metadata`) are orchestrated within `main.py` to compose the full request pipeline.

This module demonstrates clean composition-root discipline: side effects (HTTP binding, service wiring) are confined here, and the heavier logic delegated to collaborators keeps the API layer thin. The lack of degraded files and the narrow two-file footprint (`__init__.py`, `main.py`) signal that complexity has been pushed into the domain and infrastructure tiers rather than accumulating at the boundary. For engineers onboarding to the spike's HTTP surface or tracing request flows, this module is the natural starting point before descending into routing, enforcement, or region-factory logic.

Detailed file-by-file context and line-of-code metrics for `spikes/SHARED-001/api` are available in the Codebase Guide entry for this module.

_Domain hint: `Multi-region tenant data residency and access control (data sovereignty / regional data isolation)`_

## Responsibility

Provides the HTTP entry point for the SHARED-001 spike: a FastAPI application exposing REST endpoints for multi-region tenant data access, metadata lookup, regional tenant listing, and cross-region access testing. It orchestrates request handling by composing regional routing, region-specific data stores, access enforcement, and global metadata services, pulling runtime settings from `config`.

## At a glance

| Dimension | Value |
|---|---|
| Files | 2 |
| Public surface | 8 symbol(s) |
| Collaborators | 5 |
| Fan-in | 0 module(s) |
| Fan-out | 1 module(s) |

## Public surface

- `app`
- `TenantDataRequest`
- `TenantDataResponse`
- `root`
- `get_tenant_data`
- `get_tenant_metadata`
- `get_tenants_in_region`
- `test_cross_region_access`

## Depends on

_Modules this one imports from. These are the surfaces this module relies on._

- [`config`](./config.md)

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/SHARED-001/api/__init__.py` | This is an empty API package initializer file that serves as a marker to make the 'api' directory… | — |
| `spikes/SHARED-001/api/main.py` | This file implements a FastAPI-based REST API for multi-region tenant data management. It provide… | `app`, `TenantDataRequest`, `TenantDataResponse`, … (+5) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__shared__001__api.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
