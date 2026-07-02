# Module — `spikes/HUB-003/tests` (LLD)

The `spikes/HUB-003/tests` module is a leaf — zero fan-in, zero fan-out — that drives the `compiler.compiler` and `compiler.validator` collaborators at runtime but is never imported by production code. Its responsibility is to exercise both positive and negative flows of the journey manifest compiler: `test_compilation.py` verifies that example manifests compile cleanly into intermediate representation, `test_validation.py` asserts schema conformance for all sample files, and `test_negative_cases.py` ensures malformed inputs (duplicate step IDs, invalid references, missing human roles, bad loop bounds, invalid entry steps) are rejected with meaningful diagnostics. The thirteen-symbol public surface includes `test_compile_all`, `test_all_manifests`, and five dedicated negative-case test functions, plus a `main` entry point in `test_manifest.py` that offers CLI-style ad-hoc validation and JSON serialization of compiled output.

This module's isolation is intentional: it consumes the compiler package without coupling it to test infrastructure, preserving the spike's exploratory posture. The lack of dependents confirms that `test_manifest.py` serves as a manual inspection tool rather than a reusable library. Because the module is neither degraded nor cyclic, onboarding engineers can trace test failures directly to the collaborators' public APIs without navigating intermediate layers.

For the file-level breakdown of `test_compilation.py`, `test_validation.py`, `test_negative_cases.py`, `test_manifest.py`, and the package marker, consult the Codebase Guide entry for `spikes/HUB-003/tests`.

_Domain hint: `Testing / QA for a journey manifest compiler (workflow orchestration DSL)`_

## Responsibility

Provides the test suite for the HUB-003 journey compiler spike, exercising both positive and negative flows: validating example manifests against schemas, compiling them into IR, and asserting that malformed manifests (duplicate step IDs, invalid references, missing fields, bad loop params, invalid entry steps) are rejected. Also offers a CLI-style utility (`test_manifest.py`) for manual manifest validation, compilation, and JSON output. Marked as isolated in the graph — it is not imported by other modules but drives the `compiler` package at runtime.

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
| `spikes/HUB-003/tests/__init__.py` | This is an empty __init__.py file that marks the tests directory as a Python package, allowing te… | — |
| `spikes/HUB-003/tests/test_compilation.py` | Test file that validates the compiler's ability to compile all example journey manifest files by… | `test_compile_all` |
| `spikes/HUB-003/tests/test_manifest.py` | This test file provides a command-line tool for validating and compiling journey manifests. It re… | `print_validation_results`, `print_compilation_results`, `save_compiled_output`, … (+1) |
| `spikes/HUB-003/tests/test_negative_cases.py` | This file contains negative test cases for the journey compiler, verifying that the compiler corr… | `create_temp_manifest`, `test_duplicate_step_ids`, `test_invalid_step_reference`, … (+4) |
| `spikes/HUB-003/tests/test_validation.py` | This test file validates all example journey manifest files in the repository against their schem… | `test_all_manifests` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__003__tests.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
