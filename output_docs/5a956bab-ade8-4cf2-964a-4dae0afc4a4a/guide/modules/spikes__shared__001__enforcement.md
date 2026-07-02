# Module — `spikes/SHARED-001/enforcement`

_Domain hint: `Multi-region data residency and tenant access enforcement`_

## Responsibility

Enforces regional data access policies for tenants, ensuring that access requests respect the tenant's designated home region. It composes region configuration data from the `config` module to validate tenant-region bindings, authorize cross-region access checks, and block unauthorized cross-region data access. This is a leaf enforcement layer within the SHARED-001 spike, currently with no internal consumers.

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
| `spikes/SHARED-001/enforcement/__init__.py` | This is an empty initialization file for the enforcement package. It serves as a package marker,… | — |
| `spikes/SHARED-001/enforcement/region_enforcement.py` | Provides enforcement logic for validating and controlling tenant access to data based on regional… | `validate_tenant_region`, `can_access_tenant_data`, `block_cross_region_access` |

---

See also: [Modules index](index.md) — every module in this run.
