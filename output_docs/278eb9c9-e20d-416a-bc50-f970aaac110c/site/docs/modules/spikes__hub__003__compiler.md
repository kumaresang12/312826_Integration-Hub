# Module — `spikes/HUB-003/compiler`

_Domain hint: `Workflow/journey orchestration compilation (agentic workflow definition tooling)`_

## Responsibility

Provides a journey manifest compiler toolchain that loads, validates, and compiles journey workflow definitions (JSON manifests) into a normalized graph representation. It exposes both a CLI (`main`) and a programmatic API (`compile_journey`) that orchestrate loading manifests from disk (`loader`), schema-based validation (`validator`), typed Pydantic modeling (`models`), and semantic checks (uniqueness, reference integrity, reachability, loop/human-in-the-loop constraints) to produce a `CompiledJourney` with edges and an entry point. This is an isolated spike module with no other in-repo consumers or dependencies.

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

See also: [Modules index](index.md) — every module in this run.
