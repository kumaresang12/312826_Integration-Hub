# Module — `event-library` (LLD)

The `event-library` module exists solely to package and distribute `reinvention-ai-kafka`, a reusable Kafka producer utility designed for other Reinvention AI modules to publish events to Kafka topics. The public surface exposes one symbol — `reinvention-ai-kafka` itself — yet the substrate reveals zero fan-in and zero fan-out, meaning no tracked in-repo consumers or dependencies currently reference this module. The two files present (`pyproject.toml` and `README.md`) contain only packaging metadata and usage documentation; the actual implementation resides elsewhere or was excluded from the analyzed source set.

This isolation poses a navigation challenge: without visible dependents, it is unclear whether the library is consumed by modules outside the scanned codebase, deployed as a standalone artifact, or orphaned. The absence of collaborators and dependency modules suggests that if `event-library` is active, its coupling to the rest of the system occurs at runtime or through external package repositories rather than compile-time imports within this repository. Readers should verify whether the library is published to an internal PyPI index and check the deployment manifests for consuming services.

For file-level details and the full packaging configuration, see the Codebase Guide entry for `event-library`, which enumerates both `README.md` and `pyproject.toml` in context.

_Domain hint: `Event streaming / messaging infrastructure (Kafka producer library)`_

## Responsibility

Packages and documents the `reinvention-ai-kafka` library, a reusable Kafka producer utility intended for other Reinvention AI modules to publish events to Kafka topics. This directory only contains packaging metadata (`pyproject.toml`) and usage documentation (`README.md`); the actual implementation is not included in the provided files. The module is currently isolated in the dependency graph, indicating no in-repo consumers or dependencies are tracked here.

## At a glance

| Dimension | Value |
|---|---|
| Files | 2 |
| Public surface | 1 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `reinvention-ai-kafka`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `event-library/README.md` | This README documents the reinvention-ai-kafka package, a reusable Kafka producer library for Rei… | — |
| `event-library/pyproject.toml` | This is a Python package configuration file (pyproject.toml) that defines the build system requir… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/event__library.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
