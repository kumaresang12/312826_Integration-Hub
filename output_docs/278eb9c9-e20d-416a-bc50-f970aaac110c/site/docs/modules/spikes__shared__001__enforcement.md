# Module — `spikes/SHARED-001/enforcement`

_Domain hint: `multi-tenant data residency and regional access compliance`_

## Responsibility

Provides region-based access control enforcement for tenants, validating tenant regional assignments and gating cross-region data access according to configured policies. Consumes configuration from the `config` module and coordinates with `router.region_router` to determine tenant region routing before applying enforcement decisions.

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
| `spikes/SHARED-001/enforcement/__init__.py` | This is an empty __init__.py file that marks the 'enforcement' directory as a Python package, all… | — |
| `spikes/SHARED-001/enforcement/region_enforcement.py` | This file enforces region-based access control for tenants, validating whether tenants can access… | `validate_tenant_region`, `can_access_tenant_data`, `block_cross_region_access` |

---

See also: [Modules index](index.md) — every module in this run.
