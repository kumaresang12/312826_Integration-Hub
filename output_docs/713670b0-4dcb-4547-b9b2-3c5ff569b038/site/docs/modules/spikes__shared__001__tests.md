# Module — `spikes/SHARED-001/tests`

_Domain hint: `Multi-region tenant data residency and routing (spike prototype)`_

## Responsibility

Contains the test suite for the SHARED-001 spike, validating multi-region tenant data isolation and routing. Tests cover region routing (tenant-to-region mapping), data residency enforcement (blocking cross-region access), global metadata lookups, and end-to-end integration flows across the router, regions, enforcement, and metadata modules of the spike.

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
| `spikes/SHARED-001/tests/__init__.py` | This is an empty test package initializer file that marks the 'tests' directory as a Python packa… | — |
| `spikes/SHARED-001/tests/test_data_residency.py` | This test file validates data residency enforcement rules by verifying that tenants can only acce… | `test_data_residency` |
| `spikes/SHARED-001/tests/test_end_to_end.py` | Provides end-to-end integration tests that validate the complete flow of request routing, region… | `test_end_to_end` |
| `spikes/SHARED-001/tests/test_global_metadata.py` | This test file validates the global metadata module's functionality, ensuring that tenant configu… | `test_global_metadata` |
| `spikes/SHARED-001/tests/test_region_routing.py` | This test file validates the region routing functionality, ensuring that tenant IDs are correctly… | `test_region_routing` |

---

See also: [Modules index](index.md) — every module in this run.
