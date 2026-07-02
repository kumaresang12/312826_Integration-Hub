# Module — `spikes/HUB-003/compiler`

_Domain hint: `Workflow/journey orchestration - manifest compilation and validation`_

## Responsibility

This module implements a journey manifest compiler as a standalone spike (HUB-003). It provides end-to-end functionality for loading JSON journey manifests, validating them against JSON schemas via Pydantic models and `jsonschema`, and compiling them into normalized `CompiledJourney` graph representations with checks for unique step IDs, valid references, loop constraints, and human-in-the-loop step configurations. It exposes both a programmatic API (`compile_journey`, `validate_manifest`) and a command-line interface (`main`) for validating or compiling manifests. The graph indicates this module is isolated with no fan-in or fan-out to other project modules, consistent with its spike/prototype nature.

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
| `spikes/HUB-003/compiler/__init__.py` | This file serves as the package initializer for the compiler module. It is currently empty, indic… | — |
| `spikes/HUB-003/compiler/cli.py` | This file provides the command-line interface for the journey compiler. It defines a main() funct… | `main` |
| `spikes/HUB-003/compiler/compiler.py` | This file is the main compiler for journey manifests. It orchestrates validation, graph analysis… | `CompilationError`, `compile_journey` |
| `spikes/HUB-003/compiler/loader.py` | This file is responsible for loading journey manifests from JSON files, detecting their types, an… | `load_manifest`, `detect_journey_type`, `get_schema_path`, … (+1) |
| `spikes/HUB-003/compiler/models.py` | Defines Pydantic data models for journey compilation, including step configurations, control flow… | `StepParams`, `StepConditions`, `StepLoop`, … (+5) |
| `spikes/HUB-003/compiler/validator.py` | This file provides manifest validation functionality for journey files. It validates journey mani… | `ValidationError`, `validate_manifest`, `validate_manifest_strict` |

---

See also: [Modules index](index.md) — every module in this run.
