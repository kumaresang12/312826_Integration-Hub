# Module — `spikes/HUB-003/tests` (LLD)

The `spikes/HUB-003/tests` module carries full responsibility for exercising the journey manifest compiler tooling, validating both the happy path (all example manifests compile and validate) and negative edge cases (duplicate step IDs, invalid references, missing human roles, malformed loop configurations). With 13 exported symbols including `test_compile_all`, `test_all_manifests`, and `test_invalid_step_reference`, the module defines a comprehensive test suite while also exposing CLI entrypoints like `test_manifest.py` for ad-hoc validation with text or JSON output. The public surface is unusually large for a test module because it exports both pytest test functions and standalone utility functions (`print_validation_results`, `save_compiled_output`, `create_temp_manifest`) that support interactive debugging workflows.

The module collaborates exclusively with `compiler.compiler` and `compiler.validator`, exercising those components' APIs without depending on any other modules in the dependency graph. Zero fan-in and zero fan-out confirm this is a leaf module—nothing else depends on these tests, and the tests themselves only reach outward to the compiler subsystem. This isolation is typical for a spike exploring a new DSL toolchain, but it also means the test patterns defined here (especially the negative case coverage in `test_negative_cases.py`) won't be reused by other modules unless extracted into shared fixtures or utilities.

For file-level detail on `test_compilation.py`, `test_validation.py`, `test_negative_cases.py`, and the CLI tool `test_manifest.py`, consult the **Codebase Guide** entry for this module.

_Domain hint: `Journey manifest compilation and validation testing (workflow/DSL compiler tooling)`_

## Responsibility

Provides the test suite for the HUB-003 spike's journey manifest compiler, validating both positive cases (compiling and validating all example manifests) and negative cases (rejecting invalid manifests with duplicate step IDs, invalid references, missing fields, etc.). Also includes a CLI tool (`test_manifest.py`) for ad-hoc validation and compilation of manifests with text or JSON output. The module is isolated in the dependency graph and exercises the `compiler.validator` and `compiler.compiler` components.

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
| `spikes/HUB-003/tests/__init__.py` | This is an empty test package initializer file that marks the tests directory as a Python package… | — |
| `spikes/HUB-003/tests/test_compilation.py` | This test file validates the compilation process by running the compiler against all example mani… | `test_compile_all` |
| `spikes/HUB-003/tests/test_manifest.py` | This test file provides CLI tooling to validate and compile journey manifests. It reads manifest… | `print_validation_results`, `print_compilation_results`, `save_compiled_output`, … (+1) |
| `spikes/HUB-003/tests/test_negative_cases.py` | This test file validates that the compiler correctly detects and rejects invalid journey manifest… | `create_temp_manifest`, `test_duplicate_step_ids`, `test_invalid_step_reference`, … (+4) |
| `spikes/HUB-003/tests/test_validation.py` | This test file validates example manifest files against JSON schemas using the compiler's validat… | `test_all_manifests` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__003__tests.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
