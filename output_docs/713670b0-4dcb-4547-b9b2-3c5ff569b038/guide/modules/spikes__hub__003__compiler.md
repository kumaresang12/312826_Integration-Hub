# Module — `spikes/HUB-003/compiler`

_Domain hint: `Workflow/journey manifest compilation and validation (spike prototype)`_

## Responsibility

Provides a self-contained journey manifest compilation toolchain: it loads JSON manifests from disk, detects their type, validates them against JSON Schemas and semantic rules (unique IDs, valid references, reachability), and compiles them into a normalized `CompiledJourney` graph representation with steps and edges. Exposes both a programmatic API and a CLI (`validate`/`compile` modes) for use as a standalone spike prototype; per the graph block it is currently isolated with no in-repo consumers or dependencies.

## Public surface

- `main`
- `compile_journey`
- `CompilationError`
- `load_manifest`
- `detect_journey_type`
- `get_schema_path`
- `load_and_parse_manifest`
- `validate_manifest`
- `validate_manifest_strict`
- `ValidationError`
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
| `spikes/HUB-003/compiler/__init__.py` | This file serves as the package initializer for the compiler module, marking the directory as a P… | — |
| `spikes/HUB-003/compiler/cli.py` | This file provides a command-line interface for validating and compiling journey manifests. It pa… | `main` |
| `spikes/HUB-003/compiler/compiler.py` | This file implements the journey manifest compiler, which validates manifest files against semant… | `CompilationError`, `compile_journey` |
| `spikes/HUB-003/compiler/loader.py` | This file is responsible for loading journey manifest JSON files from disk, detecting their type,… | `load_manifest`, `detect_journey_type`, `get_schema_path`, … (+1) |
| `spikes/HUB-003/compiler/models.py` | Defines Pydantic models for journey workflow compilation, including step parameters, conditions,… | `StepParams`, `StepConditions`, `StepLoop`, … (+5) |
| `spikes/HUB-003/compiler/validator.py` | Provides JSON Schema validation for journey manifest files, including loading schemas, validating… | `ValidationError`, `validate_manifest`, `validate_manifest_strict` |

---

See also: [Modules index](index.md) — every module in this run.
