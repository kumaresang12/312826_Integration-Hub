# Module — `spikes/SHARED-001/api` (LLD)

The `spikes/SHARED-001/api` module serves as the composition root for the SHARED-001 spike, assembling regional routing, tenant data retrieval, enforcement logic, and metadata lookups into a single FastAPI application. It exports eight public symbols—most notably the `app` ASGI callable and the four HTTP endpoint handlers `get_tenant_data`, `get_tenant_metadata`, `get_tenants_in_region`, and `test_cross_region_access`—that together form the HTTP surface for multi-region tenant data isolation and access control. With zero fan-in and fan-out to one module (`config`), this module sits at the top of the dependency graph, depending on four collaborators (`router.region_router`, `regions.region_factory`, `enforcement.region_enforcement`, `metadata.global_metadata`) to delegate domain concerns while it owns only the HTTP request/response boundary and application assembly.

Because it is the sole composition root, changes to wiring or middleware propagation will necessarily touch this module, and its lack of dependents means it cannot be easily reused or tested in isolation from the full FastAPI runtime. The `TenantDataRequest` and `TenantDataResponse` types published here suggest that API contracts may be shared with external callers or test suites, though the substrate shows no inbound references. Developers onboarding should recognize that this module is the single entry point for the spike's HTTP workload; understanding its public surface reveals the spike's capabilities, while its collaborator set reveals the lower-level services it orchestrates.

For the list of files that implement this module and their individual purposes, see the Codebase Guide entry for `spikes/SHARED-001/api`.

_Domain hint: `Multi-region tenant data isolation and access control (data residency / SaaS multi-tenancy)`_

## Responsibility

Provides the HTTP API surface for the SHARED-001 spike, exposing a FastAPI application (`app`) with endpoints to fetch tenant data, metadata, list tenants per region, and validate cross-region access controls. It composes the regional routing (`router.region_router`), regional store factory (`regions.region_factory`), access enforcement (`enforcement.region_enforcement`), and global metadata lookups (`metadata.global_metadata`) into a cohesive multi-region tenant data service, drawing runtime settings from the `config` module.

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
| `spikes/SHARED-001/api/__init__.py` | This is an empty package initializer file that marks the 'api' directory as a Python package. It… | — |
| `spikes/SHARED-001/api/main.py` | This file implements a FastAPI application that provides tenant data management APIs with multi-r… | `app`, `TenantDataRequest`, `TenantDataResponse`, … (+5) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__shared__001__api.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
