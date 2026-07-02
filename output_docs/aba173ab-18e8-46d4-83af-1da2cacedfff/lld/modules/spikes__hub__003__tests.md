# Module — `spikes/HUB-003/tests` (LLD)

The `spikes/HUB-003/tests` module serves as the isolated verification harness for the HUB-003 journey manifest compiler and validator, exercising both the compilation pipeline and schema validation logic via its two collaborators: `compiler.compiler` and `compiler.validator`. With zero fan-in and zero fan-out, this module sits outside the dependency graph entirely, consuming the compiler package without being consumed in turn—a characteristic leaf testing module. Its 13-symbol public surface spans positive compilation checks (`test_compile_all`, `test_all_manifests`), negative-case error detection (`test_duplicate_step_ids`, `test_invalid_step_reference`, `test_missing_human_role`), and utility functions for ad-hoc manifest inspection (`create_temp_manifest`, `print_validation_results`, `save_compiled_output`).

The isolation reflected in the substrate means this module can evolve test coverage independently, though it also signals that no other part of the system reuses its test utilities—`test_manifest.py` offers a CLI for manual validation but remains untapped as a library. The five files inside cover positive compilation (`test_compilation.py`), schema validation (`test_validation.py`), and deliberate error injection (`test_negative_cases.py`), providing broad coverage of the compiler's surface. The absence of degraded files and the clear split between test scenarios suggest a maintainable test suite, though the large public surface hints that several helpers might be candidates for consolidation or internalization if they're not genuinely reused across test files.

For the complete file manifest and per-file purpose annotations, consult the Codebase Guide entry for `spikes/HUB-003/tests`.

_Domain hint: `Testing/quality assurance for a journey manifest compilation and validation toolchain (workflow/journey orchestration domain)`_

## Responsibility

Provides the test suite for the HUB-003 spike's journey manifest compiler and validator. It exercises positive compilation across example manifests (`test_compilation.py`), schema validation of all example manifests (`test_validation.py`), negative-case error detection like duplicate step IDs and invalid references (`test_negative_cases.py`), and offers a CLI utility for ad-hoc manifest validation and compilation (`test_manifest.py`). The module is marked isolated in the dependency graph, so it stands alone as the verification harness for the sibling `compiler` package (invoking `compiler.compiler` and `compiler.validator`) without being consumed by other modules.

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
- `test_duplicate_step_ids`
- `test_invalid_step_reference`
- `test_missing_human_role`
- `test_invalid_loop_max_iterations`
- `test_invalid_entry_step`
- `run_all_negative_tests`
- `create_temp_manifest`
- `print_validation_results`
- `print_compilation_results`
- `save_compiled_output`
- `main`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-003/tests/__init__.py` | This is an empty package initializer file for the tests directory. It marks the directory as a Py… | — |
| `spikes/HUB-003/tests/test_compilation.py` | This test file validates that all example journey manifests can be successfully compiled. It iter… | `test_compile_all` |
| `spikes/HUB-003/tests/test_manifest.py` | This file provides a command-line tool for validating and compiling journey manifests. It reads a… | `print_validation_results`, `print_compilation_results`, `save_compiled_output`, … (+1) |
| `spikes/HUB-003/tests/test_negative_cases.py` | Test file that validates the compiler's error detection capabilities by testing negative cases su… | `create_temp_manifest`, `test_duplicate_step_ids`, `test_invalid_step_reference`, … (+4) |
| `spikes/HUB-003/tests/test_validation.py` | This test file validates all example manifest JSON files in the project against their schemas. It… | `test_all_manifests` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__003__tests.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
