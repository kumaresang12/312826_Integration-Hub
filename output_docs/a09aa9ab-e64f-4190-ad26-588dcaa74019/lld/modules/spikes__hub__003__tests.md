# Module — `spikes/HUB-003/tests` (LLD)

The `spikes/HUB-003/tests` module exists purely to exercise the journey compiler implemented in the sibling `compiler.compiler` and `compiler.validator` collaborators. With zero fan-in and zero fan-out, it is a true leaf module in the dependency graph—no other module depends on its thirteen exported symbols (`test_compile_all`, `test_all_manifests`, `print_validation_results`, etc.), and it depends on nothing outside its two declared collaborators. This isolation is typical for a test suite, ensuring that test infrastructure never becomes load-bearing in the production system.

The public surface is unusually large for a test module, reflecting both pytest discovery functions (like `test_compile_all`) and CLI-oriented helpers (`print_compilation_results`, `save_compiled_output`) that support manual validation workflows. The five files inside cover the entire compiler contract: positive compilation (`test_compilation.py`), schema validation (`test_validation.py`), CLI-driven workflows (`test_manifest.py`), and a dedicated negative test suite (`test_negative_cases.py`) that asserts `CompilationError` is raised for duplicate step IDs, invalid references, missing human roles, bad loop parameters, and invalid entry steps. This breadth suggests the module doubles as both an automated test harness and a developer tool for ad-hoc manifest inspection.

For the complete file listing and per-file purpose statements, consult the Codebase Guide entry for `spikes/HUB-003/tests`.

_Domain hint: `Journey manifest compilation and validation testing`_

## Responsibility

Provides the test suite for the HUB-003 journey compiler spike, covering positive compilation of example manifests, manifest validation against schemas, CLI-driven validate/compile workflows, and negative test cases ensuring invalid manifests (duplicate step IDs, invalid references, missing required fields, bad loop parameters, invalid entry steps) raise appropriate `CompilationError` exceptions. This module is isolated in the dependency graph and exists solely to exercise the sibling `compiler` package (`compiler.compiler` and `compiler.validator`).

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
| `spikes/HUB-003/tests/__init__.py` | This is an empty test package initialization file that marks the 'tests' directory as a Python pa… | — |
| `spikes/HUB-003/tests/test_compilation.py` | This test file validates the compilation of journey manifests by compiling all example manifests… | `test_compile_all` |
| `spikes/HUB-003/tests/test_manifest.py` | This test file provides command-line functionality to validate and compile journey manifests. It… | `print_validation_results`, `print_compilation_results`, `save_compiled_output`, … (+1) |
| `spikes/HUB-003/tests/test_negative_cases.py` | This file contains negative test cases for the journey compiler, validating that various invalid… | `create_temp_manifest`, `test_duplicate_step_ids`, `test_invalid_step_reference`, … (+4) |
| `spikes/HUB-003/tests/test_validation.py` | This test file validates all example journey manifest files in the project against their schemas.… | `test_all_manifests` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__003__tests.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
