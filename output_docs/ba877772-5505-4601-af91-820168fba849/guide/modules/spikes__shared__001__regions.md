# Module — `spikes/SHARED-001/regions`

_Domain hint: `Multi-tenant multi-region data residency / data storage`_

## Responsibility

Provides mock region-specific data stores for a multi-tenant, multi-region system (EU, US, AP), each offering CRUD-like operations for tenant data along with region metadata. Exposes a factory function to look up the appropriate region store by region code, enabling region-based data routing. The module is isolated in the dependency graph, suggesting it is a self-contained spike/prototype for exploring regional data partitioning.

## Public surface

- `APRegion`
- `EURegion`
- `USRegion`
- `get_region_store`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/SHARED-001/regions/__init__.py` | This is an empty package initialization file for the 'regions' module. It serves to mark the dire… | — |
| `spikes/SHARED-001/regions/ap_region.py` | Implements a mock Asia Pacific region data store for managing multi-tenant data in the AP region,… | `APRegion` |
| `spikes/SHARED-001/regions/eu_region.py` | Provides a mock EU region data store implementation for managing multi-tenant data specific to th… | `EURegion` |
| `spikes/SHARED-001/regions/region_factory.py` | Factory module that provides a centralized function to retrieve region-specific store instances b… | `get_region_store` |
| `spikes/SHARED-001/regions/us_region.py` | Implements a mock data store class for the US region (us-east-1) that manages tenant data with CR… | `USRegion` |

---

See also: [Modules index](index.md) — every module in this run.
