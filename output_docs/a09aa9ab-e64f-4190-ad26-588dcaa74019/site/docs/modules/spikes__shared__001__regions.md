# Module — `spikes/SHARED-001/regions`

_Domain hint: `Multi-region multi-tenant data storage / data residency`_

## Responsibility

Provides region-specific mock data stores for multi-tenant data management across geographic regions (EU, US, AP), along with a factory function to instantiate the appropriate region store based on a region identifier. This module is isolated in the dependency graph and appears to be a self-contained spike exploring region-based data partitioning.

## Public surface

- `APRegion`
- `EURegion`
- `USRegion`
- `get_region_store`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/SHARED-001/regions/__init__.py` | This is an empty initialization file for the regions package. It serves to mark the 'regions' dir… | — |
| `spikes/SHARED-001/regions/ap_region.py` | Provides a mock Asia Pacific region data store for managing tenant data, including operations to… | `APRegion` |
| `spikes/SHARED-001/regions/eu_region.py` | Implements a mock EU region data store for managing multi-tenant data, providing CRUD operations… | `EURegion` |
| `spikes/SHARED-001/regions/region_factory.py` | Factory module that creates and returns appropriate region store instances based on region identi… | `get_region_store` |
| `spikes/SHARED-001/regions/us_region.py` | Implements a mock US region data store for managing tenant data storage, retrieval, and existence… | `USRegion` |

---

See also: [Modules index](index.md) — every module in this run.
