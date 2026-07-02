# Module — `spikes/HUB-003/compiler` (LLD)

The `spikes/HUB-003/compiler` module implements a complete journey manifest compilation toolchain with zero inbound or outbound module dependencies, making it a true leaf in the dependency graph. It exports eighteen symbols—including the `main` CLI entry point, `compile_journey`, `load_and_parse_manifest`, and `validate_manifest_strict`—that together load JSON journey files from disk, detect their type, validate them against JSON schemas, and perform semantic checks for reference integrity, reachability, and loop constraints. This public surface supports both programmatic use and command-line invocation through `cli.py`, while the internal implementation spans `loader.py`, `validator.py`, `compiler.py`, and `models.py`.

With fan-in and fan-out both at zero, the module operates in complete isolation from the rest of the codebase, suggesting it was designed as a standalone spike rather than integrated infrastructure. The public surface exports two validation variants (`validate_manifest` and `validate_manifest_strict`) alongside distinct error types (`CompilationError` and `ValidationError`), indicating a layered error-handling strategy that separates schema failures from semantic defects. The responsibility statement calls out explicit edge-graph construction and entry-step determination as the compiler's semantic contribution beyond schema validation.

For the six files implementing this pipeline and their specific purposes, consult the Codebase Guide entry for `spikes/HUB-003/compiler`, which enumerates `loader.py`, `validator.py`, `compiler.py`, `models.py`, `cli.py`, and the package initializer.

_Domain hint: `Workflow/journey orchestration — manifest compilation and validation pipeline`_

## Responsibility

Implements a self-contained journey manifest compilation toolchain for the HUB-003 spike. Loads JSON journey manifests from disk, detects their type and validates them against JSON schemas, then performs semantic checks (unique step IDs, reference integrity, entry-step determination, loop and human-approval constraints, reachability) to produce a normalized `CompiledJourney` graph with explicit edges. Exposes this functionality through a `cli` entry point for validating or compiling manifests from the command line. The module is isolated with no inter-module dependencies in the graph.

## At a glance

| Dimension | Value |
|---|---|
| Files | 6 |
| Public surface | 18 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `main`
- `compile_journey`
- `CompilationError`
- `validate_manifest`
- `validate_manifest_strict`
- `ValidationError`
- `load_manifest`
- `load_and_parse_manifest`
- `detect_journey_type`
- `get_schema_path`
- `JourneyManifest`
- `JourneyStep`
- `CompiledJourney`
- `Edge`
- `StepParams`
- `StepConditions`
- `StepLoop`
- `StepHuman`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-003/compiler/__init__.py` | This is an empty package initializer file that marks the 'compiler' directory as a Python package… | — |
| `spikes/HUB-003/compiler/cli.py` | Provides a command-line interface for validating and compiling journey manifest files. Parses arg… | `main` |
| `spikes/HUB-003/compiler/compiler.py` | This file provides the main compiler for journey manifests, performing semantic validation checks… | `CompilationError`, `compile_journey`, `check_unique_step_ids`, … (+7) |
| `spikes/HUB-003/compiler/loader.py` | This file is responsible for loading journey manifest JSON files from disk, detecting their journ… | `load_manifest`, `detect_journey_type`, `get_schema_path`, … (+1) |
| `spikes/HUB-003/compiler/models.py` | Defines Pydantic models representing the structure of a journey execution system, including steps… | `StepParams`, `StepConditions`, `StepLoop`, … (+5) |
| `spikes/HUB-003/compiler/validator.py` | This file provides validation functionality for journey manifests against JSON schemas. It loads… | `ValidationError`, `validate_manifest`, `validate_manifest_strict` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__003__compiler.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
