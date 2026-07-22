# Module — `spikes/SHARED-001/regions`

_Domain hint: `Multi-tenant data residency / regional data partitioning`_

## Responsibility

Provides region-specific mock data stores for a multi-tenant system, with per-region implementations for EU (eu-west-1), US (us-east-1), and AP (ap-south-1) that support storing, retrieving, checking, and listing tenant data. A factory function maps region identifiers to the appropriate store instance, enabling region-based tenant data isolation. This module is isolated in the dependency graph and appears to be a self-contained spike/prototype.

## Public surface

- `APRegion`
- `EURegion`
- `USRegion`
- `get_region_store`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/SHARED-001/regions/__init__.py` | This is an empty initialization file for the 'regions' package. It marks the 'regions' directory… | — |
| `spikes/SHARED-001/regions/ap_region.py` | Implements a mock Asia Pacific region data store class (APRegion) for managing tenant data specif… | `APRegion` |
| `spikes/SHARED-001/regions/eu_region.py` | Implements a mock EU region data store for managing tenant data with operations to get, store, ch… | `EURegion` |
| `spikes/SHARED-001/regions/region_factory.py` | Factory module that provides a function to retrieve region-specific data store instances based on… | `get_region_store` |
| `spikes/SHARED-001/regions/us_region.py` | Provides a mock US region data store implementation (us-east-1) for managing tenant data in a mul… | `USRegion` |

---

See also: [Modules index](index.md) — every module in this run.
