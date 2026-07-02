# Module — `spikes/HUB-003/compiler`

_Domain hint: `Workflow/journey orchestration manifest compilation (HUB-003 spike)`_

## Responsibility

This module implements a self-contained journey manifest compiler toolchain. It loads JSON journey manifests from disk (`loader.py`), validates them against JSON Schemas and Pydantic models (`validator.py`, `models.py`), and compiles them into normalized `CompiledJourney` graph representations after checking structural invariants like unique step IDs, valid references, reachability, and loop/human-step rules (`compiler.py`). A CLI entry point (`cli.py`) exposes validation and compilation as command-line operations emitting JSON. The graph indicates this module is isolated, so it operates as a standalone spike/prototype with no other in-repo consumers or dependencies.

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
| `spikes/HUB-003/compiler/__init__.py` | This is an empty initialization file for the compiler package. It marks the compiler directory as… | — |
| `spikes/HUB-003/compiler/cli.py` | Provides a command-line interface for validating and compiling journey manifests. Parses CLI argu… | `main` |
| `spikes/HUB-003/compiler/compiler.py` | This file is the main compiler for journey manifests. It loads, validates, and compiles journey m… | `CompilationError`, `compile_journey` |
| `spikes/HUB-003/compiler/loader.py` | This file is responsible for loading and parsing journey manifest JSON files from disk. It detect… | `load_manifest`, `detect_journey_type`, `get_schema_path`, … (+1) |
| `spikes/HUB-003/compiler/models.py` | This file defines Pydantic models for representing journey workflows, including step definitions,… | `StepParams`, `StepConditions`, `StepLoop`, … (+5) |
| `spikes/HUB-003/compiler/validator.py` | Provides validation functionality for journey manifests by checking them against JSON Schemas. It… | `ValidationError`, `validate_manifest`, `validate_manifest_strict` |

---

See also: [Modules index](index.md) — every module in this run.
