# Module — `spikes/SHARED-001/tests`

_Domain hint: `Multi-region data residency and tenant routing (compliance/data sovereignty)`_

## Responsibility

Provides the test suite for the SHARED-001 spike, validating multi-region data residency architecture. Covers region routing by tenant, region-based access enforcement and cross-region blocking, global metadata lookups (tenant configs, region assignments, existence checks), and full end-to-end integration flows spanning routing, enforcement, metadata, and region factories. This module is an isolated test package with no fan-in/fan-out in the module graph.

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
| `spikes/SHARED-001/tests/__init__.py` | This is an empty package initialization file that marks the 'tests' directory as a Python package… | — |
| `spikes/SHARED-001/tests/test_data_residency.py` | Test file that validates data residency enforcement functionality, ensuring region access control… | `test_data_residency` |
| `spikes/SHARED-001/tests/test_end_to_end.py` | This test file validates the complete end-to-end integration of the system, verifying request rou… | `test_end_to_end` |
| `spikes/SHARED-001/tests/test_global_metadata.py` | This test file validates the global metadata module's functionality by verifying that tenant conf… | `test_global_metadata` |
| `spikes/SHARED-001/tests/test_region_routing.py` | This test file validates the region routing functionality, ensuring that tenant requests are corr… | `test_region_routing` |

---

See also: [Modules index](index.md) — every module in this run.
