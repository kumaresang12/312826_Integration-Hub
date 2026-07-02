# Module — `spikes/SHARED-001/enforcement` (LLD)

The `spikes/SHARED-001/enforcement` module sits at the edge of the multi-tenant data residency enforcement chain, exposing three public functions—`validate_tenant_region`, `can_access_tenant_data`, and `block_cross_region_access`—that gate whether a tenant may access data in a given region. With a fan-out of one and fan-in of zero, this is a leaf module: no other modules depend on it, meaning it represents a pure consumer of upstream services rather than a reusable building block. It draws regional policy from `config` and coordinates with `router.region_router` to resolve tenant-to-region assignments before rendering an enforcement decision.

The lack of dependents signals that enforcement decisions do not propagate outward through the architecture; instead, callers must invoke these functions directly at request boundaries or within handlers that need compliance gating. The public surface is tightly scoped to access control predicates, keeping side-effect surfaces minimal and making the module straightforward to test in isolation. The two-file footprint—an `__init__.py` and `region_enforcement.py`—reflects a single-purpose module with no internal layering.

For a file-level inventory and detailed per-file purpose statements, consult the Codebase Guide entry for `spikes/SHARED-001/enforcement`.

_Domain hint: `multi-tenant data residency and regional access compliance`_

## Responsibility

Provides region-based access control enforcement for tenants, validating tenant regional assignments and gating cross-region data access according to configured policies. Consumes configuration from the `config` module and coordinates with `router.region_router` to determine tenant region routing before applying enforcement decisions.

## At a glance

| Dimension | Value |
|---|---|
| Files | 2 |
| Public surface | 3 symbol(s) |
| Collaborators | 2 |
| Fan-in | 0 module(s) |
| Fan-out | 1 module(s) |

## Public surface

- `validate_tenant_region`
- `can_access_tenant_data`
- `block_cross_region_access`

## Depends on

_Modules this one imports from. These are the surfaces this module relies on._

- [`config`](./config.md)

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/SHARED-001/enforcement/__init__.py` | This is an empty __init__.py file that marks the 'enforcement' directory as a Python package, all… | — |
| `spikes/SHARED-001/enforcement/region_enforcement.py` | This file enforces region-based access control for tenants, validating whether tenants can access… | `validate_tenant_region`, `can_access_tenant_data`, `block_cross_region_access` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__shared__001__enforcement.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
