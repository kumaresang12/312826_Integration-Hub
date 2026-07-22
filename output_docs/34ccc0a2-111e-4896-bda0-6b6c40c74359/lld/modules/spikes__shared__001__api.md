# Module — `spikes/SHARED-001/api` (LLD)

The `spikes/SHARED-001/api` module acts as the composition root for the multi-region tenant data platform, wiring FastAPI endpoints to region routing, data stores, enforcement checks, and global metadata lookups. With a fan-out of one and fan-in of zero, it sits at the top of the dependency graph, consuming the shared `config` module for runtime settings while remaining unimported by any other module in the system. This positioning is characteristic of an application entry point: it orchestrates sibling services (`router.region_router`, `regions.region_factory`, `enforcement.region_enforcement`, `metadata.global_metadata`) without exposing reusable abstractions downstream.

The public surface exports eight symbols—`app`, `TenantDataRequest`, `TenantDataResponse`, `root`, `get_tenant_data`, `get_tenant_metadata`, `get_tenants_in_region`, and `test_cross_region_access`—offering REST endpoints for tenant data retrieval, per-region tenant enumeration, metadata access, and cross-region access-control validation. Because no dependent modules exist, these exports serve external HTTP clients rather than internal call sites, underscoring the module's boundary role. The lone dependency on `config` keeps infrastructure concerns centralized, though reviewers should verify that region-specific data-store configuration does not leak into this layer, which would tighten coupling to deployment topology.

For the two files comprising this module and their individual purposes, consult the Codebase Guide entry for `spikes/SHARED-001/api`.

_Domain hint: `Multi-region tenant data management with data residency / sovereignty enforcement`_

## Responsibility

Exposes the FastAPI HTTP layer for a multi-region tenant data platform, wiring together region routing, region-specific data stores, residency/enforcement checks, and global metadata lookups into REST endpoints. It composes services from sibling modules (`router.region_router`, `regions.region_factory`, `enforcement.region_enforcement`, `metadata.global_metadata`) and reads runtime settings from the shared `config` module (its sole graph-confirmed dependency) to serve tenant data routing, metadata retrieval, per-region tenant listings, and cross-region access-control tests.

## At a glance

| Dimension | Value |
|---|---|
| Files | 2 |
| Public surface | 8 symbol(s) |
| Collaborators | 1 |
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
| `spikes/SHARED-001/api/__init__.py` | This file serves as the package initializer for the 'api' module. It is currently empty, meaning… | — |
| `spikes/SHARED-001/api/main.py` | This file implements a FastAPI application that manages multi-region tenant data with data reside… | `TenantDataRequest`, `TenantDataResponse`, `root`, … (+5) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__shared__001__api.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
