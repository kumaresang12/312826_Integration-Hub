# Module — `spikes/HUB-003/compiler` (LLD)

The `spikes/HUB-003/compiler` module is a self-contained toolchain for loading, validating, and compiling JSON journey manifests into normalized graph representations. It exposes eighteen public symbols including `compile_journey`, `load_manifest`, `validate_manifest_strict`, and the Pydantic `JourneyManifest` model, providing a complete surface for manifest processing from disk I/O through schema validation to structural invariant checks (unique step IDs, reachability, loop and human-step constraints). The zero fan-in and zero fan-out indicate this module operates in full isolation—it has no in-repo collaborators and no other modules depend on it, a hallmark of spike code exploring a design without integration.

Because this is a standalone spike, the module owns the full compilation pipeline internally: `loader.py` handles disk reads, `validator.py` applies JSON Schema and Pydantic validation (surfacing `ValidationError`), `compiler.py` performs graph normalization and emits `CompilationError` on structural violations, and `cli.py` wraps the workflow as a command-line tool. The absence of dependencies means every capability—schema discovery via `get_schema_path`, journey-type detection, strict vs. lenient validation modes—lives within these six files. This insularity simplifies experimentation but also signals that any production adoption will require extracting reusable layers and integrating them into the broader codebase.

For the complete file inventory and line-level breakdown of `loader.py`, `validator.py`, `compiler.py`, `models.py`, `cli.py`, and `__init__.py`, consult the **Codebase Guide** entry for `spikes/HUB-003/compiler`.

_Domain hint: `Workflow/journey orchestration manifest compilation (HUB-003 spike)`_

## Responsibility

This module implements a self-contained journey manifest compiler toolchain. It loads JSON journey manifests from disk (`loader.py`), validates them against JSON Schemas and Pydantic models (`validator.py`, `models.py`), and compiles them into normalized `CompiledJourney` graph representations after checking structural invariants like unique step IDs, valid references, reachability, and loop/human-step rules (`compiler.py`). A CLI entry point (`cli.py`) exposes validation and compilation as command-line operations emitting JSON. The graph indicates this module is isolated, so it operates as a standalone spike/prototype with no other in-repo consumers or dependencies.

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
| `spikes/HUB-003/compiler/__init__.py` | This is an empty initialization file for the compiler package. It marks the compiler directory as… | — |
| `spikes/HUB-003/compiler/cli.py` | Provides a command-line interface for validating and compiling journey manifests. Parses CLI argu… | `main` |
| `spikes/HUB-003/compiler/compiler.py` | This file is the main compiler for journey manifests. It loads, validates, and compiles journey m… | `CompilationError`, `compile_journey` |
| `spikes/HUB-003/compiler/loader.py` | This file is responsible for loading and parsing journey manifest JSON files from disk. It detect… | `load_manifest`, `detect_journey_type`, `get_schema_path`, … (+1) |
| `spikes/HUB-003/compiler/models.py` | This file defines Pydantic models for representing journey workflows, including step definitions,… | `StepParams`, `StepConditions`, `StepLoop`, … (+5) |
| `spikes/HUB-003/compiler/validator.py` | Provides validation functionality for journey manifests by checking them against JSON Schemas. It… | `ValidationError`, `validate_manifest`, `validate_manifest_strict` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__003__compiler.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
