# Module — `spikes/SHARED-001/enforcement`

_Domain hint: `Multi-tenant data residency / regional access control`_

## Responsibility

Enforces data residency and cross-region access rules for tenants, validating that a tenant can only access data belonging to their assigned region and blocking unauthorized cross-region operations. It composes region configuration from the `config` module (per the graph) and references `router.region_router` for region resolution.

## Public surface

- `validate_tenant_region`
- `can_access_tenant_data`
- `block_cross_region_access`

## Collaborators

- `config`
- `router.region_router`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/SHARED-001/enforcement/__init__.py` | This is an empty package initialization file for the enforcement module. It serves as a marker to… | — |
| `spikes/SHARED-001/enforcement/region_enforcement.py` | This file enforces data residency rules by validating that tenants can only access data from thei… | `validate_tenant_region`, `can_access_tenant_data`, `block_cross_region_access` |

---

See also: [Modules index](index.md) — every module in this run.
