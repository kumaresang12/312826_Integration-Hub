# Module — `spikes/SHARED-001/api` (LLD)

The `spikes/SHARED-001/api` module serves as the composition root for the Multi-Region Data Residency spike, assembling the region router, regional data adapters, enforcement layer, and global metadata store into a single FastAPI application. With a fan-out of 1 and zero fan-in, it sits at the top of the dependency graph, depending on `config` for runtime settings while exposing eight public symbols—`app`, `TenantDataRequest`, `TenantDataResponse`, `root`, `get_tenant_data`, `get_tenant_metadata`, `get_tenants_in_region`, and `test_cross_region_access`—that define the HTTP surface. No other modules depend on this one, confirming its role as the application entry point rather than a reusable library component.

The module composes five collaborators: it pulls runtime settings from `config`, delegates region-aware routing to `router.region_router`, obtains regional data adapters via `regions.region_factory`, enforces residency constraints through `enforcement.region_enforcement`, and queries the tenant–region mapping from `metadata.global_metadata`. This direct wiring of side-effect surfaces and orchestration logic is appropriate for a composition root but would constitute a layering violation if downstream modules began depending on `api`. The public surface includes both the FastAPI `app` instance and individual endpoint functions, giving callers flexibility to mount the application or invoke handlers directly during testing.

For a walkthrough of the two files that implement this surface—`__init__.py` and `main.py`—consult the **Codebase Guide** entry for `spikes/SHARED-001/api`.

_Domain hint: `Multi-region data residency / tenant data access API`_

## Responsibility

Exposes the HTTP surface for the Multi-Region Data Residency spike as a FastAPI application. Defines request/response models and endpoints for fetching tenant data, retrieving tenant metadata, listing tenants per region, and testing cross-region access enforcement. It composes the region routing (`router.region_router`), regional data adapters (`regions.region_factory`), residency enforcement (`enforcement.region_enforcement`), and the global metadata store (`metadata.global_metadata`), pulling runtime settings from `config`.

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
| `spikes/SHARED-001/api/__init__.py` | This is an empty package initializer file that marks the 'api' directory as a Python package, all… | — |
| `spikes/SHARED-001/api/main.py` | This file implements a FastAPI-based Multi-Region Data Residency API that routes tenant data requ… | `TenantDataRequest`, `TenantDataResponse`, `root`, … (+5) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__shared__001__api.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
