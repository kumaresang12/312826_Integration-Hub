# Module — `spikes/SHARED-001/regions`

_Domain hint: `Multi-region tenant data storage / data residency`_

## Responsibility

Provides regional data store implementations for tenant data, with separate mock stores for EU, US, and Asia Pacific regions. Exposes a factory function (`get_region_store`) that maps region identifiers to their corresponding region store instances, enabling region-aware tenant data operations (store, retrieve, existence check, list). This module is currently isolated in the dependency graph.

## Public surface

- `APRegion`
- `EURegion`
- `USRegion`
- `get_region_store`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/SHARED-001/regions/__init__.py` | This is an empty package initializer file for the 'regions' module. It marks the 'regions' direct… | — |
| `spikes/SHARED-001/regions/ap_region.py` | Implements the APRegion class, a mock data store for managing tenant data specific to the Asia Pa… | `APRegion` |
| `spikes/SHARED-001/regions/eu_region.py` | Implements a mock EU region data store for managing tenant data specific to the EU region. Provid… | `EURegion` |
| `spikes/SHARED-001/regions/region_factory.py` | Factory module responsible for creating and returning the appropriate region data store instance… | `get_region_store` |
| `spikes/SHARED-001/regions/us_region.py` | Provides a mock US region data store implementation for managing tenant data with basic CRUD oper… | `USRegion` |

---

See also: [Modules index](index.md) — every module in this run.
