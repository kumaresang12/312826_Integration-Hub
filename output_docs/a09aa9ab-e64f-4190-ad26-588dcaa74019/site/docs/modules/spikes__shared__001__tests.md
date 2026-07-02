# Module — `spikes/SHARED-001/tests`

_Domain hint: `Multi-region data residency and tenant routing (compliance/geo-partitioning)`_

## Responsibility

Contains the test suite for the SHARED-001 spike, validating multi-region tenant data handling across four concerns: region routing (`test_region_routing`), data residency enforcement (`test_data_residency`), global tenant metadata management (`test_global_metadata`), and full end-to-end integration flows (`test_end_to_end`). The module is isolated in the dependency graph, exercising sibling spike modules (`router.region_router`, `regions.region_factory`, `enforcement.region_enforcement`, `metadata.global_metadata`) via runtime sys.path manipulation rather than package imports.

## Public surface

- `test_region_routing`
- `test_data_residency`
- `test_global_metadata`
- `test_end_to_end`

## Collaborators

- `router.region_router`
- `regions.region_factory`
- `enforcement.region_enforcement`
- `metadata.global_metadata`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/SHARED-001/tests/__init__.py` | This is an empty package initializer file that marks the 'tests' directory as a Python package, a… | — |
| `spikes/SHARED-001/tests/test_data_residency.py` | This test file validates data residency enforcement mechanisms, ensuring that tenant data access… | `test_data_residency` |
| `spikes/SHARED-001/tests/test_end_to_end.py` | Provides comprehensive end-to-end integration tests that verify the complete flow of request rout… | `test_end_to_end` |
| `spikes/SHARED-001/tests/test_global_metadata.py` | This test file validates the global metadata module's functionality for managing tenant configura… | `test_global_metadata` |
| `spikes/SHARED-001/tests/test_region_routing.py` | This test file validates the region routing functionality of the router module, ensuring that ten… | `test_region_routing` |

---

See also: [Modules index](index.md) — every module in this run.
