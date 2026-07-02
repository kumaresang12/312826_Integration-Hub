# Module — `spikes/SHARED-001/api` (LLD)

The `spikes/SHARED-001/api` module serves as the composition root for the multi-region tenant data residency spike, exposing a FastAPI application that orchestrates regional routing, enforcement, and metadata retrieval. With a fan-in of zero and fan-out of one, it sits at the top of the dependency graph, importing `router.region_router` for region-aware request routing, `regions.region_factory` for backend instantiation, `enforcement.region_enforcement` for cross-region policy checks, and `metadata.global_metadata` for tenant lookups, while pulling runtime configuration from the `config` module. This composition pattern isolates HTTP concerns in `main.py` and delegates all domain logic to collaborators, keeping the public surface—eight exported symbols including `app`, `get_tenant_data`, `get_tenant_metadata`, `get_tenants_in_region`, and `test_cross_region_access`—focused on endpoint definitions and request/response models (`TenantDataRequest`, `TenantDataResponse`).

Because no modules depend on `api`, it functions as a pure leaf in the reverse direction, meaning changes to its endpoint signatures or FastAPI wiring won't ripple through the codebase. The single outbound dependency on `config` (fan-out of one) limits coupling to runtime settings, while the four additional collaborators reflect the intentional fan-out at the composition boundary. The lack of degraded files and the clear public surface make this module straightforward to reason about during reviews or integration work.

For a full file listing and per-file purpose statements, consult the Codebase Guide entry for `spikes/SHARED-001/api`.

_Domain hint: `Multi-region tenant data residency and access control (data sovereignty / regional isolation)`_

## Responsibility

Exposes a FastAPI HTTP service that provides multi-region, tenant-scoped data access. It composes internal components — `router.region_router` for region routing, `regions.region_factory` for regional data backends, `enforcement.region_enforcement` for cross-region access policy checks, and `metadata.global_metadata` for tenant metadata — into REST endpoints (tenant data, metadata, regional listings, and cross-region access testing), while pulling settings from the `config` module.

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
| `spikes/SHARED-001/api/__init__.py` | This file serves as the package initializer for the 'api' module. It is currently empty, which ty… | — |
| `spikes/SHARED-001/api/main.py` | This file implements a FastAPI service that provides multi-region tenant data access with region-… | `TenantDataRequest`, `TenantDataResponse`, `root`, … (+5) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__shared__001__api.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
