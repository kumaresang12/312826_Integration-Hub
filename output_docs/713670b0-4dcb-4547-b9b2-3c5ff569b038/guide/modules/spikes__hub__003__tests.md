# Module — `spikes/HUB-003/tests`

_Domain hint: `Testing for a journey manifest compilation/validation system (workflow orchestration DSL)`_

## Responsibility

Provides the test suite for the HUB-003 journey manifest compiler spike, covering positive validation of example manifests, end-to-end compilation of all manifests, negative test cases for error detection (duplicate step IDs, invalid references, missing fields, invalid loop/entry configurations), and a CLI test harness for validating and compiling individual manifests with optional JSON output. This module is isolated in the dependency graph and exercises the sibling `compiler.validator` and `compiler.compiler` modules directly.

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
| `spikes/HUB-003/tests/test_compilation.py` | This test file validates the journey manifest compilation process by attempting to compile all ex… | `test_compile_all` |
| `spikes/HUB-003/tests/test_manifest.py` | This file is a test/CLI script for validating and compiling journey manifests. It provides comman… | `print_validation_results`, `print_compilation_results`, `save_compiled_output`, … (+1) |
| `spikes/HUB-003/tests/test_negative_cases.py` | This file contains negative test cases for the journey compiler, validating that it correctly det… | `create_temp_manifest`, `test_duplicate_step_ids`, `test_invalid_step_reference`, … (+4) |
| `spikes/HUB-003/tests/test_validation.py` | This test file validates example journey manifest files against their schemas by iterating throug… | `test_all_manifests` |

---

See also: [Modules index](index.md) — every module in this run.
