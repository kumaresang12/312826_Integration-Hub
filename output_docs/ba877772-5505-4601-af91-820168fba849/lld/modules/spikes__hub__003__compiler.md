# Module — `spikes/HUB-003/compiler` (LLD)

The `spikes/HUB-003/compiler` module is a self-contained prototype implementing journey manifest compilation and validation with no coupling to the broader codebase—its fan-in and fan-out are both zero, marking it as an isolated spike. It exposes eighteen symbols across its public surface, including `compile_journey` and `validate_manifest` as primary entry points, alongside domain models like `JourneyManifest`, `JourneyStep`, and exception types `CompilationError` and `ValidationError`. The module orchestrates loading JSON manifests via `load_manifest`, validating them against JSON schemas and Pydantic constraints in `validator.py`, and compiling them into normalized graph representations with checks for unique step IDs, valid references, and loop constraints.

All functionality is delivered through six files spanning CLI (`cli.py`), orchestration (`compiler.py`), schema-driven validation (`validator.py`), manifest loading (`loader.py`), and Pydantic models (`models.py`). The `main` function in `cli.py` provides a command-line interface for validating or compiling manifests, while `compile_journey` offers programmatic access to the full pipeline. Because the module has no external collaborators, consumers must interact directly with its exported symbols rather than relying on dependency injection or shared abstractions—this is characteristic of spike architecture, where integration costs are deferred in favor of rapid prototyping.

For a detailed file-by-file breakdown of the module's internal structure, see the **Codebase Guide** entry for `spikes/HUB-003/compiler`.

_Domain hint: `Workflow/journey orchestration - manifest compilation and validation`_

## Responsibility

This module implements a journey manifest compiler as a standalone spike (HUB-003). It provides end-to-end functionality for loading JSON journey manifests, validating them against JSON schemas via Pydantic models and `jsonschema`, and compiling them into normalized `CompiledJourney` graph representations with checks for unique step IDs, valid references, loop constraints, and human-in-the-loop step configurations. It exposes both a programmatic API (`compile_journey`, `validate_manifest`) and a command-line interface (`main`) for validating or compiling manifests. The graph indicates this module is isolated with no fan-in or fan-out to other project modules, consistent with its spike/prototype nature.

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

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__003__compiler.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
