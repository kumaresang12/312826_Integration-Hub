# Module — `spikes/SHARED-001/tests`

_Domain hint: `Multi-region tenant data residency and routing (compliance/infrastructure)`_

## Responsibility

Provides the test suite for the SHARED-001 spike, validating region-based tenant routing, data residency enforcement, global metadata access, and full end-to-end integration flows. This module is isolated in the dependency graph and exercises the spike's internal components (`router.region_router`, `regions.region_factory`, `enforcement.region_enforcement`, `metadata.global_metadata`) via standalone test scripts.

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
| `spikes/SHARED-001/tests/__init__.py` | This is an empty Python package initializer file for the tests directory. It marks the tests dire… | — |
| `spikes/SHARED-001/tests/test_data_residency.py` | Contains tests for data residency enforcement functionality, verifying that cross-region data acc… | `test_data_residency` |
| `spikes/SHARED-001/tests/test_end_to_end.py` | This file contains end-to-end integration tests for the complete system flow, testing routing, re… | `test_end_to_end` |
| `spikes/SHARED-001/tests/test_global_metadata.py` | This test file validates the global metadata module's functionality, ensuring that tenant configu… | `test_global_metadata` |
| `spikes/SHARED-001/tests/test_region_routing.py` | This test file validates the region routing functionality, ensuring that tenant requests are corr… | `test_region_routing` |

---

See also: [Modules index](index.md) — every module in this run.
