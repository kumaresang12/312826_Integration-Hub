# Module — `spikes/HUB-003/compiler` (LLD)

The `spikes/HUB-003/compiler` module is a self-contained prototype toolchain for loading, validating, and compiling journey workflow manifests into normalized graph structures. With zero fan-in and zero fan-out, this leaf module has no in-repo collaborators—it exists as a standalone spike for exploring manifest compilation semantics before integration into the broader codebase. Its public surface exposes eighteen symbols including `compile_journey`, `load_manifest`, `validate_manifest_strict`, and the `JourneyManifest` Pydantic model, giving API consumers programmatic access to the full validation and compilation pipeline as well as a CLI entry point via `main`.

The module's design stacks three responsibilities: `loader.py` handles disk I/O and journey-type detection, `validator.py` wraps JSON Schema validation and enforces semantic rules like unique step IDs and edge reachability, and `compiler.py` assembles a `CompiledJourney` graph from validated manifests. Because it carries no dependencies on other modules, the compiler can evolve its manifest schema and validation logic without rippling changes through the system. The isolation also means it cannot yet trigger side effects in surrounding infrastructure—any runtime integration will require explicit wiring when this spike graduates from exploration to production.

Readers exploring the internals should consult the Codebase Guide entry for `spikes/HUB-003/compiler`, which enumerates all six files and their individual purposes within the validation pipeline.

_Domain hint: `Workflow/journey manifest compilation and validation (spike prototype)`_

## Responsibility

Provides a self-contained journey manifest compilation toolchain: it loads JSON manifests from disk, detects their type, validates them against JSON Schemas and semantic rules (unique IDs, valid references, reachability), and compiles them into a normalized `CompiledJourney` graph representation with steps and edges. Exposes both a programmatic API and a CLI (`validate`/`compile` modes) for use as a standalone spike prototype; per the graph block it is currently isolated with no in-repo consumers or dependencies.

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
| `spikes/HUB-003/compiler/__init__.py` | This file serves as the package initializer for the compiler module, marking the directory as a P… | — |
| `spikes/HUB-003/compiler/cli.py` | This file provides a command-line interface for validating and compiling journey manifests. It pa… | `main` |
| `spikes/HUB-003/compiler/compiler.py` | This file implements the journey manifest compiler, which validates manifest files against semant… | `CompilationError`, `compile_journey` |
| `spikes/HUB-003/compiler/loader.py` | This file is responsible for loading journey manifest JSON files from disk, detecting their type,… | `load_manifest`, `detect_journey_type`, `get_schema_path`, … (+1) |
| `spikes/HUB-003/compiler/models.py` | Defines Pydantic models for journey workflow compilation, including step parameters, conditions,… | `StepParams`, `StepConditions`, `StepLoop`, … (+5) |
| `spikes/HUB-003/compiler/validator.py` | Provides JSON Schema validation for journey manifest files, including loading schemas, validating… | `ValidationError`, `validate_manifest`, `validate_manifest_strict` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__003__compiler.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
