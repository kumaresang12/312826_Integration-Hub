# Module — `spikes/HUB-003/compiler`

_Domain hint: `Workflow/journey orchestration — manifest compilation and validation pipeline`_

## Responsibility

This module implements a journey manifest compiler for the HUB-003 spike. It loads JSON journey manifest files, validates them against JSON schemas, performs semantic checks (unique step IDs, reference integrity, entry-point identification, loop and human-approval constraints, reachability), and compiles them into a normalized `CompiledJourney` graph with explicit edges. It exposes both a programmatic API and a CLI entry point for end-to-end compilation and error reporting. The module is currently isolated with no in-graph consumers.

## Public surface

- `main`
- `compile_journey`
- `CompilationError`
- `load_manifest`
- `load_and_parse_manifest`
- `detect_journey_type`
- `get_schema_path`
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
| `spikes/HUB-003/compiler/__init__.py` | This is an empty package initialization file that marks the 'compiler' directory as a Python pack… | — |
| `spikes/HUB-003/compiler/cli.py` | This file provides the command-line interface for the journey manifest compiler. It orchestrates… | `main` |
| `spikes/HUB-003/compiler/compiler.py` | This file is the main compiler module responsible for validating and compiling journey manifests.… | `CompilationError`, `compile_journey`, `check_unique_step_ids`, … (+8) |
| `spikes/HUB-003/compiler/loader.py` | This file provides functionality for loading and parsing journey manifest JSON files. It handles… | `load_manifest`, `detect_journey_type`, `get_schema_path`, … (+1) |
| `spikes/HUB-003/compiler/models.py` | Defines Pydantic models for journey workflow compilation, including step configurations (paramete… | `StepParams`, `StepConditions`, `StepLoop`, … (+5) |
| `spikes/HUB-003/compiler/validator.py` | This file provides validation functionality for journey manifest JSON files against JSON schemas.… | `ValidationError`, `validate_manifest`, `validate_manifest_strict` |

---

See also: [Modules index](index.md) — every module in this run.
