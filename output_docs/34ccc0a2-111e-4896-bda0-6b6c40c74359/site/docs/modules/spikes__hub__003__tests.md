# Module — `spikes/HUB-003/tests`

_Domain hint: `Journey manifest compilation and validation testing (workflow/DSL compiler tooling)`_

## Responsibility

Provides the test suite for the HUB-003 spike's journey manifest compiler, validating both positive cases (compiling and validating all example manifests) and negative cases (rejecting invalid manifests with duplicate step IDs, invalid references, missing fields, etc.). Also includes a CLI tool (`test_manifest.py`) for ad-hoc validation and compilation of manifests with text or JSON output. The module is isolated in the dependency graph and exercises the `compiler.validator` and `compiler.compiler` components.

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
| `spikes/HUB-003/tests/__init__.py` | This is an empty test package initializer file that marks the tests directory as a Python package… | — |
| `spikes/HUB-003/tests/test_compilation.py` | This test file validates the compilation process by running the compiler against all example mani… | `test_compile_all` |
| `spikes/HUB-003/tests/test_manifest.py` | This test file provides CLI tooling to validate and compile journey manifests. It reads manifest… | `print_validation_results`, `print_compilation_results`, `save_compiled_output`, … (+1) |
| `spikes/HUB-003/tests/test_negative_cases.py` | This test file validates that the compiler correctly detects and rejects invalid journey manifest… | `create_temp_manifest`, `test_duplicate_step_ids`, `test_invalid_step_reference`, … (+4) |
| `spikes/HUB-003/tests/test_validation.py` | This test file validates example manifest files against JSON schemas using the compiler's validat… | `test_all_manifests` |

---

See also: [Modules index](index.md) — every module in this run.
