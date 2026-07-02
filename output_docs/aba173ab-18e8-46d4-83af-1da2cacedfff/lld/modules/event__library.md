# Module — `event-library` (LLD)

The `event-library` module packages the `reinvention-ai-kafka` library, a reusable Kafka producer intended for distribution outside this repository. With zero fan-in and zero fan-out, it stands isolated from the rest of the codebase—no sibling modules import from it, and it imports from none of them. This topology confirms it is built and consumed as a standalone package, decoupled from the monorepo's internal dependency graph.

Its public surface exposes a single symbol, `reinvention-ai-kafka`, while the directory itself holds only packaging metadata (`pyproject.toml` with hatchling) and installation documentation (`README.md`). The absence of Python source files here signals that the actual implementation lives elsewhere—likely vendored at build time or maintained in a separate repository—and this module serves purely as a distribution envelope. For teams onboarding to the event-streaming infrastructure, this module provides no behavioral entry points within the current codebase; instead, it defines how external consumers should install and configure the library.

Because no modules depend on `event-library`, changes to its packaging manifest will not ripple through the system's build or import topology. The Codebase Guide entry for `event-library` enumerates both files in detail, offering context on environment variables, usage patterns, and the intended audience for this packaged artifact.

_Domain hint: `Event streaming / Kafka messaging infrastructure`_

## Responsibility

Packages a reusable Kafka producer library (`reinvention-ai-kafka`) intended to be consumed by other Reinvention AI modules. This directory contains only packaging metadata (`pyproject.toml` using hatchling) and documentation (`README.md`) describing installation, usage, environment configuration, and package structure. It is isolated in the current dependency graph, indicating it is distributed as a standalone package rather than imported directly from sibling modules in this repository.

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
| `event-library/README.md` | This README file documents the reinvention-ai-kafka package, a reusable Kafka producer library de… | `reinvention-ai-kafka` |
| `event-library/pyproject.toml` | Defines the Python package metadata and build configuration for the reinvention-ai-kafka library.… | `reinvention-ai-kafka` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/event__library.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
