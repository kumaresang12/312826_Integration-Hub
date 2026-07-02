# Module — `spikes/SHARED-001/tests`

_Domain hint: `Multi-region / multi-tenant data residency and routing infrastructure`_

## Responsibility

Provides the test suite for the SHARED-001 spike, validating multi-region tenant infrastructure. Contains unit tests for region routing, data residency enforcement, and global metadata access, plus end-to-end integration tests that exercise the full flow across `router.region_router`, `regions.region_factory`, `enforcement.region_enforcement`, and `metadata.global_metadata`. The module is isolated in the dependency graph (no fan-in/fan-out), consistent with its role as a leaf-level test package.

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
| `spikes/SHARED-001/tests/test_data_residency.py` | This test file validates data residency enforcement mechanisms, ensuring that tenant data remains… | `test_data_residency` |
| `spikes/SHARED-001/tests/test_end_to_end.py` | This file contains end-to-end integration tests that validate the complete flow of request routin… | `test_end_to_end` |
| `spikes/SHARED-001/tests/test_global_metadata.py` | Test file for validating global metadata functionality. Tests accessibility of global metadata ac… | `test_global_metadata` |
| `spikes/SHARED-001/tests/test_region_routing.py` | This test file validates the region routing functionality by testing tenant-to-region mappings, r… | `test_region_routing` |

---

See also: [Modules index](index.md) — every module in this run.
