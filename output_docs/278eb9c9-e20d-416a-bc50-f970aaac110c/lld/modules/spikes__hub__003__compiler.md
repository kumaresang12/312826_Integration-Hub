# Module — `spikes/HUB-003/compiler` (LLD)

The `spikes/HUB-003/compiler` module implements a standalone journey manifest compiler toolchain that transforms JSON workflow definitions into validated, graph-structured `CompiledJourney` objects. It exposes both a CLI entry point (`main` in `cli.py`) and a programmatic `compile_journey` API (`compiler.py`) that orchestrate manifest loading (`load_manifest` from `loader.py`), JSON Schema validation (`validate_manifest` and `validate_manifest_strict` via `validator.py`), and Pydantic-based modeling (`JourneyManifest`, `JourneyStep` in `models.py`) to enforce semantic constraints—step ID uniqueness, reference integrity, reachability from the entry point, and prohibition of loops or human-in-the-loop steps outside terminal positions. The public surface exports eighteen symbols across loader utilities, validator functions, core compiler logic, typed models, and error classes (`CompilationError`, `ValidationError`), offering fine-grained control over each compilation stage.

With zero fan-in and zero fan-out, this module operates as an isolated spike: no other in-repo modules depend on it, and it consumes no in-repo collaborators. This isolation makes it straightforward to evaluate or extract independently, but also means the compiler's integration surface remains undefined—future consumers will need to decide whether to adopt the programmatic API or invoke the CLI as a subprocess. The lack of downstream dependents suggests the spike is still exploratory; production adoption would typically surface at least one composition root or integration point elsewhere in the codebase.

For the six files that make up this module and their individual responsibilities, consult the **Codebase Guide** entry for `spikes/HUB-003/compiler`.

_Domain hint: `Workflow/journey orchestration compilation (agentic workflow definition tooling)`_

## Responsibility

Provides a journey manifest compiler toolchain that loads, validates, and compiles journey workflow definitions (JSON manifests) into a normalized graph representation. It exposes both a CLI (`main`) and a programmatic API (`compile_journey`) that orchestrate loading manifests from disk (`loader`), schema-based validation (`validator`), typed Pydantic modeling (`models`), and semantic checks (uniqueness, reference integrity, reachability, loop/human-in-the-loop constraints) to produce a `CompiledJourney` with edges and an entry point. This is an isolated spike module with no other in-repo consumers or dependencies.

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
- `StepParams`
- `StepConditions`
- `StepLoop`
- `StepHuman`
- `Edge`
- `CompiledJourney`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-003/compiler/__init__.py` | This is an empty initialization file that marks the 'compiler' directory as a Python package, all… | — |
| `spikes/HUB-003/compiler/cli.py` | This file provides the command-line interface for the journey manifest compiler. It exposes a mai… | `main` |
| `spikes/HUB-003/compiler/compiler.py` | This file implements the core journey manifest compiler, which validates, checks semantic constra… | `CompilationError`, `compile_journey` |
| `spikes/HUB-003/compiler/loader.py` | This file is responsible for loading and parsing journey manifest JSON files from the filesystem.… | `load_manifest`, `detect_journey_type`, `get_schema_path`, … (+1) |
| `spikes/HUB-003/compiler/models.py` | Defines Pydantic models for representing journey workflows, including steps, conditions, loops, h… | `StepParams`, `StepConditions`, `StepLoop`, … (+5) |
| `spikes/HUB-003/compiler/validator.py` | This file provides manifest validation functionality for journey files. It validates journey mani… | `ValidationError`, `validate_manifest`, `validate_manifest_strict` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__003__compiler.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
