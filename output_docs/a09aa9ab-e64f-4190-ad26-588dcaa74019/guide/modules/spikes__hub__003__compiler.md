# Module — `spikes/HUB-003/compiler`

_Domain hint: `Workflow/journey orchestration — manifest compilation and validation pipeline`_

## Responsibility

Implements a self-contained journey manifest compilation toolchain for the HUB-003 spike. Loads JSON journey manifests from disk, detects their type and validates them against JSON schemas, then performs semantic checks (unique step IDs, reference integrity, entry-step determination, loop and human-approval constraints, reachability) to produce a normalized `CompiledJourney` graph with explicit edges. Exposes this functionality through a `cli` entry point for validating or compiling manifests from the command line. The module is isolated with no inter-module dependencies in the graph.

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

See also: [Modules index](index.md) — every module in this run.
