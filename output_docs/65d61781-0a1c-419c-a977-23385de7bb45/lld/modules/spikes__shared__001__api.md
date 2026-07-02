# Module — `spikes/SHARED-001/api` (LLD)

The `spikes/SHARED-001/api` module serves as the composition root for the multi-region tenant data residency spike, hosting a FastAPI application that exposes four REST endpoints—`get_tenant_data`, `get_tenant_metadata`, `get_tenants_in_region`, and `test_cross_region_access`—which together route tenant requests to the correct regional data store while enforcing residency rules. With a fan-in of zero and fan-out of one, this module sits at the edge of the dependency graph: nothing depends on it, making it a pure entrypoint leaf, while it depends only on `config` at the module level and composes `router.region_router`, `regions.region_factory`, `enforcement.region_enforcement`, and `metadata.global_metadata` as collaborators to orchestrate the request flow.

The public surface of eight symbols includes the `app` instance (the FastAPI object itself) and typed request/response models (`TenantDataRequest`, `TenantDataResponse`) alongside the handler functions. This composition-root pattern keeps side-effect wiring and HTTP concerns isolated from the business logic in the collaborator modules, allowing those components to remain testable and transport-agnostic. The `/` root endpoint and the four tenant-facing routes form the sole HTTP boundary for the spike.

For the file manifest and per-file purpose annotations inside this module, consult the **Codebase Guide** entry for `spikes/SHARED-001/api`, which details `main.py` and the package marker.

_Domain hint: `Multi-region tenant data residency / regional data governance`_

## Responsibility

Provides the FastAPI-based HTTP entrypoint for the SHARED-001 spike on multi-region tenant data residency. It exposes REST endpoints (`get_tenant_data`, `get_tenant_metadata`, `get_tenants_in_region`, `test_cross_region_access`) that route tenant requests to the correct regional data store while enforcing residency rules, composing the `router.region_router`, `regions.region_factory`, `enforcement.region_enforcement`, and `metadata.global_metadata` components and reading settings from `config`.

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
| `spikes/SHARED-001/api/__init__.py` | This is an empty initialization file that marks the 'api' directory as a Python package, allowing… | — |
| `spikes/SHARED-001/api/main.py` | This file implements a FastAPI-based REST API service that manages multi-region tenant data with… | `app`, `TenantDataRequest`, `TenantDataResponse`, … (+5) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__shared__001__api.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
