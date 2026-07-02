# Module — `spikes/SHARED-001/enforcement`

_Domain hint: `Multi-tenant data residency / regional access control`_

## Responsibility

Enforces data residency and cross-region access rules for tenants, providing validation logic to determine whether a tenant is permitted to access data from a given region and to block unauthorized cross-region access attempts. It depends on `config` (for region configuration) and the `router.region_router` module to resolve tenant-to-region assignments.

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
| `spikes/SHARED-001/enforcement/__init__.py` | This is an empty Python package initialization file for the enforcement module. It serves to mark… | — |
| `spikes/SHARED-001/enforcement/region_enforcement.py` | This file enforces data residency rules by validating whether tenants can access data from specif… | `validate_tenant_region`, `can_access_tenant_data`, `block_cross_region_access` |

---

See also: [Modules index](index.md) — every module in this run.
