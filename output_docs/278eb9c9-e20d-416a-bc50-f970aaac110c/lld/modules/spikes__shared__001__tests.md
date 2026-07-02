# Module — `spikes/SHARED-001/tests` (LLD)

The `spikes/SHARED-001/tests` module carries the complete test suite for the multi-region data residency spike, exercising the system's compliance and sovereignty guarantees. It exposes four test entry points—`test_data_residency`, `test_end_to_end`, `test_global_metadata`, and `test_region_routing`—that validate tenant-to-region routing, cross-region access blocking, and global metadata lookup flows. With zero fan-in and zero fan-out, this is a leaf module that consumes but does not participate in the dependency graph, allowing it to exercise collaborators in isolation without introducing coupling back into the production code.

The suite depends on `router.region_router`, `regions.region_factory`, `enforcement.region_enforcement`, and `metadata.global_metadata`, assembling them into integration scenarios that span the full request lifecycle. `test_region_routing.py` targets tenant-based region selection, `test_data_residency.py` confirms enforcement boundaries, `test_global_metadata.py` verifies configuration lookups, and `test_end_to_end.py` chains all four collaborators into a single flow. This composition mirrors the production wiring without duplicating it, keeping the test harness decoupled from the module graph while still achieving end-to-end coverage.

For the five files inside this module and their individual purposes, see the Codebase Guide entry for `spikes/SHARED-001/tests`.

_Domain hint: `Multi-region data residency and tenant routing (compliance/data sovereignty)`_

## Responsibility

Provides the test suite for the SHARED-001 spike, validating multi-region data residency architecture. Covers region routing by tenant, region-based access enforcement and cross-region blocking, global metadata lookups (tenant configs, region assignments, existence checks), and full end-to-end integration flows spanning routing, enforcement, metadata, and region factories. This module is an isolated test package with no fan-in/fan-out in the module graph.

## At a glance

| Dimension | Value |
|---|---|
| Files | 5 |
| Public surface | 4 symbol(s) |
| Collaborators | 4 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `test_data_residency`
- `test_end_to_end`
- `test_global_metadata`
- `test_region_routing`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/SHARED-001/tests/__init__.py` | This is an empty package initialization file that marks the 'tests' directory as a Python package… | — |
| `spikes/SHARED-001/tests/test_data_residency.py` | Test file that validates data residency enforcement functionality, ensuring region access control… | `test_data_residency` |
| `spikes/SHARED-001/tests/test_end_to_end.py` | This test file validates the complete end-to-end integration of the system, verifying request rou… | `test_end_to_end` |
| `spikes/SHARED-001/tests/test_global_metadata.py` | This test file validates the global metadata module's functionality by verifying that tenant conf… | `test_global_metadata` |
| `spikes/SHARED-001/tests/test_region_routing.py` | This test file validates the region routing functionality, ensuring that tenant requests are corr… | `test_region_routing` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__shared__001__tests.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
