# Module — `spikes/SHARED-001/enforcement` (LLD)

The `spikes/SHARED-001/enforcement` module carries responsibility for validating tenant operations against regional data residency policies, ensuring that cross-region data access remains blocked when boundaries are violated. It exports a focused public surface of three functions—`validate_tenant_region`, `can_access_tenant_data`, and `block_cross_region_access`—that compose configuration data from the `config` module and coordinate with `router.region_router` to apply geographic compliance rules at enforcement checkpoints throughout the system.

With zero fan-in, this module currently sits as a leaf in the dependency graph despite its policy-enforcement role, suggesting either that residency checks are not yet wired into request paths or that enforcement occurs outside the catalogued module boundaries. Its single fan-out dependency on `config` anchors policy decisions to declarative tenant-region mappings, while the collaborator relationship with `router.region_router` implies that routing logic must surface region metadata for enforcement functions to evaluate. The absence of dependent modules raises a design question: where do `validate_tenant_region` and `can_access_tenant_data` get invoked, and should those call sites become explicit dependents in the module graph?

For the two files implementing this surface and their internal structure, consult the Codebase Guide entry for `spikes/SHARED-001/enforcement`.

_Domain hint: `Multi-tenant data residency and regional compliance enforcement`_

## Responsibility

Enforces regional data residency and access control policies for tenants, validating that tenant operations occur within their designated region and blocking unauthorized cross-region data access. Composes configuration data from the `config` module and coordinates with region routing logic to apply geographic data boundary rules.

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
| `spikes/SHARED-001/enforcement/__init__.py` | This is an empty package initializer file for the 'enforcement' module. It serves to mark the dir… | — |
| `spikes/SHARED-001/enforcement/region_enforcement.py` | This file enforces regional data residency and access control rules by validating tenant region m… | `validate_tenant_region`, `can_access_tenant_data`, `block_cross_region_access` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__shared__001__enforcement.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
