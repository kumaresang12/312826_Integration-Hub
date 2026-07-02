# Module — `spikes/SHARED-001/regions`

_Domain hint: `Multi-region tenant data storage / data residency`_

## Responsibility

Provides mock region-specific data stores for multi-region tenant data management, with per-region implementations for EU, US, and Asia Pacific, plus a factory function to select the correct store by region identifier. This is an isolated module (no fan-in/fan-out in the graph), likely serving as a self-contained spike/prototype for exploring region-based data partitioning.

## Public surface

- `EURegion`
- `USRegion`
- `APRegion`
- `get_region_store`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/SHARED-001/regions/__init__.py` | This is an empty initialization file for the 'regions' package. It serves to mark the directory a… | — |
| `spikes/SHARED-001/regions/ap_region.py` | Provides a mock implementation of an Asia Pacific region data store for managing tenant data, inc… | `APRegion` |
| `spikes/SHARED-001/regions/eu_region.py` | Provides the EURegion class, a mock EU region data store for managing tenant data with pre-popula… | `EURegion` |
| `spikes/SHARED-001/regions/region_factory.py` | Factory module that provides a single function to instantiate and return the appropriate region-s… | `get_region_store` |
| `spikes/SHARED-001/regions/us_region.py` | This file implements a mock US region data store for managing tenant data. It provides methods to… | `USRegion` |

---

See also: [Modules index](index.md) — every module in this run.
