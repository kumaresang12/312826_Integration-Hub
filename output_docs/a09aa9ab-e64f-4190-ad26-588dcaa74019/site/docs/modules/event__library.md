# Module — `event-library`

_Domain hint: `Event streaming / messaging infrastructure (Kafka producer library)`_

## Responsibility

Packages and distributes `reinvention-ai-kafka`, a reusable Kafka producer library intended to be installed by other Reinvention AI modules for emitting Kafka messages. This directory contains only the package manifest (`pyproject.toml`) and usage documentation (`README.md`); it is an isolated module in the dependency graph, meaning no other modules in this repository currently import from it — it is consumed externally as a published Python package.

## Public surface

- `reinvention-ai-kafka`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `event-library/README.md` | This file serves as documentation for the reinvention-ai-kafka package, a reusable Kafka producer… | — |
| `event-library/pyproject.toml` | Defines the Python package configuration for reinvention-ai-kafka, specifying the build system (P… | — |

---

See also: [Modules index](index.md) — every module in this run.
