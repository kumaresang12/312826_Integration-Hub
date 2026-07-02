# Module — `spikes/HUB-003/tests` (LLD)

The `spikes/HUB-003/tests` module carries full test coverage for the journey manifest compiler spike, exercising both the `compiler.validator` and `compiler.compiler` collaborators through positive validation paths, end-to-end compilation workflows, and negative cases that stress error detection. With 13 symbols on its public surface—ranging from `test_compile_all` and `test_all_manifests` to targeted fixtures like `test_duplicate_step_ids` and `test_invalid_loop_max_iterations`—the suite provides both programmatic test harnesses and a CLI entry point (`main`, `print_validation_results`, `save_compiled_output`) for manual validation and JSON export of compiled output. The module's zero fan-in and fan-out reflect its role as a pure leaf in the dependency graph: it imports the sibling compiler modules but is never imported by production code, maintaining strict test isolation.

Internally, five files partition the surface: `test_validation.py` iterates over example manifests to confirm schema adherence, `test_compilation.py` drives end-to-end compilation of all manifests, `test_negative_cases.py` captures error-path coverage (duplicate step IDs, invalid references, missing human roles, malformed loop/entry configurations), and `test_manifest.py` surfaces a CLI harness for ad-hoc validation and compilation with optional JSON persistence. The zero dependent-modules count signals that this is a terminal test module—no downstream code depends on its fixtures or helpers—making it safe to refactor or extend without ripple effects. For file-level detail and purpose annotations, see the Codebase Guide entry for `spikes/HUB-003/tests`.

_Domain hint: `Testing for a journey manifest compilation/validation system (workflow orchestration DSL)`_

## Responsibility

Provides the test suite for the HUB-003 journey manifest compiler spike, covering positive validation of example manifests, end-to-end compilation of all manifests, negative test cases for error detection (duplicate step IDs, invalid references, missing fields, invalid loop/entry configurations), and a CLI test harness for validating and compiling individual manifests with optional JSON output. This module is isolated in the dependency graph and exercises the sibling `compiler.validator` and `compiler.compiler` modules directly.

## At a glance

| Dimension | Value |
|---|---|
| Files | 5 |
| Public surface | 13 symbol(s) |
| Collaborators | 2 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `test_compile_all`
- `test_all_manifests`
- `print_validation_results`
- `print_compilation_results`
- `save_compiled_output`
- `main`
- `create_temp_manifest`
- `test_duplicate_step_ids`
- `test_invalid_step_reference`
- `test_missing_human_role`
- `test_invalid_loop_max_iterations`
- `test_invalid_entry_step`
- `run_all_negative_tests`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-003/tests/__init__.py` | This is an empty __init__.py file that marks the 'tests' directory as a Python package, allowing… | — |
| `spikes/HUB-003/tests/test_compilation.py` | This test file validates the journey manifest compilation process by attempting to compile all ex… | `test_compile_all` |
| `spikes/HUB-003/tests/test_manifest.py` | This file is a test/CLI script for validating and compiling journey manifests. It provides comman… | `print_validation_results`, `print_compilation_results`, `save_compiled_output`, … (+1) |
| `spikes/HUB-003/tests/test_negative_cases.py` | This file contains negative test cases for the journey compiler, validating that it correctly det… | `create_temp_manifest`, `test_duplicate_step_ids`, `test_invalid_step_reference`, … (+4) |
| `spikes/HUB-003/tests/test_validation.py` | This test file validates example journey manifest files against their schemas by iterating throug… | `test_all_manifests` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__003__tests.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
