# Module — `spikes/SHARED-001/enforcement`

_Domain hint: `Multi-tenant data residency and regional compliance enforcement`_

## Responsibility

Enforces regional data residency and access control policies for tenants, validating that tenant operations occur within their designated region and blocking unauthorized cross-region data access. Composes configuration data from the `config` module and coordinates with region routing logic to apply geographic data boundary rules.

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
| `spikes/SHARED-001/enforcement/__init__.py` | This is an empty package initializer file for the 'enforcement' module. It serves to mark the dir… | — |
| `spikes/SHARED-001/enforcement/region_enforcement.py` | This file enforces regional data residency and access control rules by validating tenant region m… | `validate_tenant_region`, `can_access_tenant_data`, `block_cross_region_access` |

---

See also: [Modules index](index.md) — every module in this run.
