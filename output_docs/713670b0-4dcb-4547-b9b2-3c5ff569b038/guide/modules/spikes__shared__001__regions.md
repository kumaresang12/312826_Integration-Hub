# Module — `spikes/SHARED-001/regions`

_Domain hint: `Multi-region tenant data storage / data residency`_

## Responsibility

Provides region-specific mock data stores for tenant data across multiple geographic regions (EU, US, Asia Pacific), along with a factory function for instantiating the appropriate regional store based on a region identifier. Each regional class offers CRUD-style operations for tenant data management with pre-populated test data. This module is isolated in the dependency graph, suggesting it functions as a self-contained spike/prototype for exploring multi-region data storage patterns.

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
| `spikes/SHARED-001/regions/eu_region.py` | Defines a mock EU region data store class that manages tenant data storage and retrieval operatio… | `EURegion` |
| `spikes/SHARED-001/regions/region_factory.py` | Factory module that provides a function to instantiate region-specific data store objects based o… | `get_region_store` |
| `spikes/SHARED-001/regions/us_region.py` | Provides a mock US region data store implementation for managing tenant data in the us-east-1 reg… | `USRegion` |

---

See also: [Modules index](index.md) — every module in this run.
