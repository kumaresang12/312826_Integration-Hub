# Module — `spikes/SHARED-001/enforcement` (LLD)

The `spikes/SHARED-001/enforcement` module carries responsibility for enforcing data residency and cross-region access rules, exposing three validation primitives: `validate_tenant_region`, `can_access_tenant_data`, and `block_cross_region_access`. This public surface provides the decision logic that gates tenant data access based on regional assignments, preventing unauthorized cross-region reads. The module depends on `config` for region metadata and on `router.region_router` to resolve which region a given tenant belongs to, establishing itself as a policy layer above the routing infrastructure.

With zero fan-in, no other modules currently consume this enforcement logic, suggesting either that integration is incomplete or that access control happens through a different mechanism elsewhere in the codebase. The single dependency (`config`) and the reference to `router.region_router` as a collaborator indicate a layered design where enforcement sits downstream of both configuration and routing decisions, yet the absence of dependents means the enforcement rules are not yet wired into any request path or service boundary. This isolation may reflect the spike's exploratory nature, but it also signals that the access control capabilities remain dormant until a consuming module surfaces.

The module contains two files, neither degraded, with `region_enforcement.py` housing the core validation logic. For the complete file inventory and per-file purpose statements, see the Codebase Guide entry for `spikes/SHARED-001/enforcement`.

_Domain hint: `Multi-tenant data residency / regional access control`_

## Responsibility

Enforces data residency and cross-region access rules for tenants, providing validation logic to determine whether a tenant is permitted to access data from a given region and to block unauthorized cross-region access attempts. It depends on `config` (for region configuration) and the `router.region_router` module to resolve tenant-to-region assignments.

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
| `spikes/SHARED-001/enforcement/__init__.py` | This is an empty Python package initialization file for the enforcement module. It serves to mark… | — |
| `spikes/SHARED-001/enforcement/region_enforcement.py` | This file enforces data residency rules by validating whether tenants can access data from specif… | `validate_tenant_region`, `can_access_tenant_data`, `block_cross_region_access` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__shared__001__enforcement.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
