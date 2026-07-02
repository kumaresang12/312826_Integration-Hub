# Module — `spikes/HUB-003/tests`

_Domain hint: `Journey manifest compilation/validation testing (workflow or process orchestration DSL)`_

## Responsibility

Provides the test suite for the HUB-003 spike's journey manifest compiler and validator. Contains positive tests that compile and validate all example manifests, negative tests that assert proper error handling for malformed manifests (duplicate IDs, invalid references, missing fields, bad loop iterations, invalid entry steps), and a CLI utility script for ad-hoc manifest validation/compilation with JSON output. The module is isolated in the dependency graph, exercising the `compiler.validator` and `compiler.compiler` components directly.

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
| `spikes/HUB-003/tests/__init__.py` | This is an empty __init__.py file that marks the 'tests' directory as a Python package, allowing… | — |
| `spikes/HUB-003/tests/test_compilation.py` | This file contains tests for the compilation functionality. It validates that example manifest fi… | `test_compile_all` |
| `spikes/HUB-003/tests/test_manifest.py` | This file is a test/utility script that provides command-line validation and compilation of journ… | `print_validation_results`, `print_compilation_results`, `save_compiled_output`, … (+1) |
| `spikes/HUB-003/tests/test_negative_cases.py` | This file contains negative test cases for the journey compiler, validating that various invalid… | `create_temp_manifest`, `test_duplicate_step_ids`, `test_invalid_step_reference`, … (+4) |
| `spikes/HUB-003/tests/test_validation.py` | This test file validates all example manifest JSON files in the project against their schemas to… | `test_all_manifests` |

---

See also: [Modules index](index.md) — every module in this run.
