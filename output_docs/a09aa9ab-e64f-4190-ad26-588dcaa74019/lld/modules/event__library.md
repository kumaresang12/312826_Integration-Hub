# Module — `event-library` (LLD)

The `event-library` module packages and distributes `reinvention-ai-kafka`, a reusable Kafka producer library designed for external consumption by other Reinvention AI modules. Located at `event-library/`, this directory is a leaf module with zero fan-in and zero fan-out within the repository's dependency graph—no sibling modules import from it, and it imports nothing from them. The two files present (`pyproject.toml` and `README.md`) establish the package manifest and usage documentation, making this a pure distribution boundary rather than an active participant in the system's internal dependency structure.

Because `event-library` has no collaborators and no dependents inside this repository, engineers will not encounter import statements referencing it during routine code navigation. Its public surface exports the single name `reinvention-ai-kafka`, which downstream consumers install as a standalone Python package. This isolation insulates the rest of the codebase from event-streaming concerns but also means changes here will not trigger internal ripple effects—the coupling surface is entirely external. Engineers onboarding to `event-library` should expect to work in a packaging and documentation context rather than a typical application module with runtime call chains.

For the list of files inside `event-library/` and their individual purposes, consult the Codebase Guide entry for this module.

_Domain hint: `Event streaming / messaging infrastructure (Kafka producer library)`_

## Responsibility

Packages and distributes `reinvention-ai-kafka`, a reusable Kafka producer library intended to be installed by other Reinvention AI modules for emitting Kafka messages. This directory contains only the package manifest (`pyproject.toml`) and usage documentation (`README.md`); it is an isolated module in the dependency graph, meaning no other modules in this repository currently import from it — it is consumed externally as a published Python package.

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
| `event-library/README.md` | This file serves as documentation for the reinvention-ai-kafka package, a reusable Kafka producer… | — |
| `event-library/pyproject.toml` | Defines the Python package configuration for reinvention-ai-kafka, specifying the build system (P… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/event__library.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
