# Module — `spikes/HUB-003/tests` (LLD)

The `spikes/HUB-003/tests` module carries the testing responsibility for the HUB-003 spike's journey manifest compiler and validator, exercising both `compiler.compiler` and `compiler.validator` directly. With a fan-in and fan-out of zero, this module sits as a leaf in the dependency graph—no other modules call into it, and it imports only the two compiler collaborators it tests. This isolation is typical for test suites, though it means the module exists outside the main runtime composition tree and cannot be reached through normal application flow.

The public surface exports thirteen symbols spanning three test categories: positive compilation tests (`test_compile_all`, `test_all_manifests`), negative validation tests for malformed manifests (`test_duplicate_step_ids`, `test_invalid_step_reference`, `test_missing_human_role`, `test_invalid_loop_max_iterations`, `test_invalid_entry_step`), and CLI utility functions for ad-hoc validation (`print_validation_results`, `print_compilation_results`, `save_compiled_output`, `main`, `create_temp_manifest`). The utility script at `test_manifest.py` provides a command-line interface for developers to validate and compile manifests outside the test runner, emitting JSON output for inspection. The negative cases in `test_negative_cases.py` assert that the validator correctly rejects duplicate IDs, dangling step references, and invalid loop iteration counts, confirming the compiler's error-handling surface.

For the file-by-file breakdown and internal organization of this test suite, see the Codebase Guide entry for `spikes/HUB-003/tests`.

_Domain hint: `Journey manifest compilation/validation testing (workflow or process orchestration DSL)`_

## Responsibility

Provides the test suite for the HUB-003 spike's journey manifest compiler and validator. Contains positive tests that compile and validate all example manifests, negative tests that assert proper error handling for malformed manifests (duplicate IDs, invalid references, missing fields, bad loop iterations, invalid entry steps), and a CLI utility script for ad-hoc manifest validation/compilation with JSON output. The module is isolated in the dependency graph, exercising the `compiler.validator` and `compiler.compiler` components directly.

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
| `spikes/HUB-003/tests/test_compilation.py` | This file contains tests for the compilation functionality. It validates that example manifest fi… | `test_compile_all` |
| `spikes/HUB-003/tests/test_manifest.py` | This file is a test/utility script that provides command-line validation and compilation of journ… | `print_validation_results`, `print_compilation_results`, `save_compiled_output`, … (+1) |
| `spikes/HUB-003/tests/test_negative_cases.py` | This file contains negative test cases for the journey compiler, validating that various invalid… | `create_temp_manifest`, `test_duplicate_step_ids`, `test_invalid_step_reference`, … (+4) |
| `spikes/HUB-003/tests/test_validation.py` | This test file validates all example manifest JSON files in the project against their schemas to… | `test_all_manifests` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__003__tests.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
