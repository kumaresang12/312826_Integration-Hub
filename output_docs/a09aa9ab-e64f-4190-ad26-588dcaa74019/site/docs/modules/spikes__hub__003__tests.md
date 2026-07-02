# Module — `spikes/HUB-003/tests`

_Domain hint: `Journey manifest compilation and validation testing`_

## Responsibility

Provides the test suite for the HUB-003 journey compiler spike, covering positive compilation of example manifests, manifest validation against schemas, CLI-driven validate/compile workflows, and negative test cases ensuring invalid manifests (duplicate step IDs, invalid references, missing required fields, bad loop parameters, invalid entry steps) raise appropriate `CompilationError` exceptions. This module is isolated in the dependency graph and exists solely to exercise the sibling `compiler` package (`compiler.compiler` and `compiler.validator`).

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

## Collaborators

- `compiler.compiler`
- `compiler.validator`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-003/tests/__init__.py` | This is an empty test package initialization file that marks the 'tests' directory as a Python pa… | — |
| `spikes/HUB-003/tests/test_compilation.py` | This test file validates the compilation of journey manifests by compiling all example manifests… | `test_compile_all` |
| `spikes/HUB-003/tests/test_manifest.py` | This test file provides command-line functionality to validate and compile journey manifests. It… | `print_validation_results`, `print_compilation_results`, `save_compiled_output`, … (+1) |
| `spikes/HUB-003/tests/test_negative_cases.py` | This file contains negative test cases for the journey compiler, validating that various invalid… | `create_temp_manifest`, `test_duplicate_step_ids`, `test_invalid_step_reference`, … (+4) |
| `spikes/HUB-003/tests/test_validation.py` | This test file validates all example journey manifest files in the project against their schemas.… | `test_all_manifests` |

---

See also: [Modules index](index.md) — every module in this run.
