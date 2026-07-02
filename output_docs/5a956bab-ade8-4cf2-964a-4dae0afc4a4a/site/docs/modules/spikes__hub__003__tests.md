# Module — `spikes/HUB-003/tests`

_Domain hint: `Testing / QA for a journey manifest compiler (workflow orchestration DSL)`_

## Responsibility

Provides the test suite for the HUB-003 journey compiler spike, exercising both positive and negative flows: validating example manifests against schemas, compiling them into IR, and asserting that malformed manifests (duplicate step IDs, invalid references, missing fields, bad loop params, invalid entry steps) are rejected. Also offers a CLI-style utility (`test_manifest.py`) for manual manifest validation, compilation, and JSON output. Marked as isolated in the graph — it is not imported by other modules but drives the `compiler` package at runtime.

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
| `spikes/HUB-003/tests/__init__.py` | This is an empty __init__.py file that marks the tests directory as a Python package, allowing te… | — |
| `spikes/HUB-003/tests/test_compilation.py` | Test file that validates the compiler's ability to compile all example journey manifest files by… | `test_compile_all` |
| `spikes/HUB-003/tests/test_manifest.py` | This test file provides a command-line tool for validating and compiling journey manifests. It re… | `print_validation_results`, `print_compilation_results`, `save_compiled_output`, … (+1) |
| `spikes/HUB-003/tests/test_negative_cases.py` | This file contains negative test cases for the journey compiler, verifying that the compiler corr… | `create_temp_manifest`, `test_duplicate_step_ids`, `test_invalid_step_reference`, … (+4) |
| `spikes/HUB-003/tests/test_validation.py` | This test file validates all example journey manifest files in the repository against their schem… | `test_all_manifests` |

---

See also: [Modules index](index.md) — every module in this run.
