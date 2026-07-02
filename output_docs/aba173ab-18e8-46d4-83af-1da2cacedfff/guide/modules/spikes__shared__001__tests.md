# Module — `spikes/SHARED-001/tests`

_Domain hint: `Multi-region tenant data residency and request routing (compliance / geo-isolation)`_

## Responsibility

This module contains the test suite for the SHARED-001 spike, validating region-based tenant routing and data residency enforcement. It exercises four main areas: global metadata lookup (`test_global_metadata`), region routing of tenant requests (`test_region_routing`), data residency and cross-region access controls (`test_data_residency`), and end-to-end integration flows combining routing, enforcement, and metadata (`test_end_to_end`). The graph indicates this module is isolated in the dependency graph (likely because the tests import sibling spike code via `sys.path` manipulation rather than as a proper package), but at runtime it exercises the `router.region_router`, `regions.region_factory`, `enforcement.region_enforcement`, and `metadata.global_metadata` components of the spike.

## Public surface

- `test_data_residency`
- `test_end_to_end`
- `test_global_metadata`
- `test_region_routing`

## Collaborators

- `router.region_router`
- `regions.region_factory`
- `enforcement.region_enforcement`
- `metadata.global_metadata`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/SHARED-001/tests/__init__.py` | This is an empty Python package initializer file that marks the 'tests' directory as a Python pac… | — |
| `spikes/SHARED-001/tests/test_data_residency.py` | This file tests data residency enforcement mechanisms by validating tenant-region access controls… | `test_data_residency` |
| `spikes/SHARED-001/tests/test_end_to_end.py` | This file contains end-to-end integration tests that verify the complete flow of region-based req… | `test_end_to_end` |
| `spikes/SHARED-001/tests/test_global_metadata.py` | This test file validates the global metadata module's functionality, ensuring that tenant configu… | `test_global_metadata` |
| `spikes/SHARED-001/tests/test_region_routing.py` | This test file validates the region routing functionality, ensuring that tenant requests are corr… | `test_region_routing` |

---

See also: [Modules index](index.md) — every module in this run.
