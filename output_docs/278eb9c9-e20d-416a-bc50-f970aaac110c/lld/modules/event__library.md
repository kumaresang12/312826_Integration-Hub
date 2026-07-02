# Module — `event-library` (LLD)

The `event-library` directory packages `reinvention-ai-kafka`, a reusable Kafka producer library designed to publish events from Reinvention AI platform modules to Kafka topics. Its responsibility is purely organizational: `pyproject.toml` configures the hatchling build backend and declares package metadata, while `README.md` documents installation and usage patterns for downstream consumers. The public surface exports a single symbol, `reinvention-ai-kafka`, yet the substrate reveals zero fan-in and zero fan-out—no other analyzed module currently imports from it, and it declares no internal dependencies on the rest of the codebase.

This isolation is significant. A library module with no dependents in the graph either serves external consumers outside the analyzed scope, or represents a newly introduced capability not yet wired into active code paths. Engineers adopting `reinvention-ai-kafka` should verify whether integration points exist beyond this repository's boundaries, or whether upcoming work will establish the first internal caller and bring this module into the active dependency network.

For the complete file inventory and provenance details, consult the **Codebase Guide** entry for `event-library`, which enumerates both `README.md` and `pyproject.toml` with their full purposes.

_Domain hint: `Event-driven messaging / Kafka integration for the Reinvention AI platform`_

## Responsibility

Packages and documents the `reinvention-ai-kafka` library, a reusable Kafka producer used by Reinvention AI modules to publish events to Kafka topics. This directory contains only packaging metadata (`pyproject.toml` using the hatchling build backend) and a `README.md` describing installation and usage; it is currently isolated in the dependency graph, meaning no other analyzed modules import from or feed into it here.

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
| `event-library/README.md` | Documents the reinvention-ai-kafka package, a reusable Kafka producer library for Reinvention AI… | — |
| `event-library/pyproject.toml` | Defines the build system configuration and metadata for the reinvention-ai-kafka Python package.… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/event__library.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
