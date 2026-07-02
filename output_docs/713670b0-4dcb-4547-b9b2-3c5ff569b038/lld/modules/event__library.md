# Module — `event-library` (LLD)

The `event-library` module packages and distributes `reinvention-ai-kafka`, a reusable Kafka producer and event-handling utility designed for external consumption rather than direct in-repo use. With a fan-in and fan-out both at zero, this module sits entirely outside the current codebase's internal dependency graph—no other modules import from it or contribute to it. Its public surface exports a single symbol, `reinvention-ai-kafka`, and its collaborators are limited to `kafka-python` (the runtime dependency) and `setuptools` (the build tooling).

This isolation reflects the module's role as a library artifact rather than an application component. The two files—`README.md` and `pyproject.toml`—contain only packaging metadata, dependency declarations, and usage documentation; there is no application logic here. Downstream consumers are expected to install the package via a registry and import it as a third-party dependency, which explains why no modules within this repository declare it as a collaborator.

For implementers maintaining or versioning the library, the Codebase Guide entry for `event-library` enumerates both files and their specific purposes, offering the canonical reference for what ships in each release.

_Domain hint: `Shared infrastructure library for Kafka-based event streaming`_

## Responsibility

Packages and distributes the `reinvention-ai-kafka` library — a reusable Kafka producer/event-handling utility intended to be consumed by other Reinvention AI modules. This directory contains only packaging and documentation artifacts (`README.md`, `pyproject.toml`) that declare metadata, dependencies (notably `kafka-python`), and installation/usage guidance. The module is isolated in the current dependency graph, meaning no in-repo modules currently import from or feed into it; it is meant to be published and consumed externally.

## At a glance

| Dimension | Value |
|---|---|
| Files | 2 |
| Public surface | 1 symbol(s) |
| Collaborators | 2 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `reinvention-ai-kafka`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `event-library/README.md` | Provides documentation for the reinvention-ai-kafka package, explaining how to install and use th… | — |
| `event-library/pyproject.toml` | Defines the Python package metadata, dependencies, and build configuration for the reinvention-ai… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/event__library.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
