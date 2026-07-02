# Module — `event-library`

_Domain hint: `Event streaming / Kafka messaging infrastructure`_

## Responsibility

Packages a reusable Kafka producer library (`reinvention-ai-kafka`) intended to be consumed by other Reinvention AI modules. This directory contains only packaging metadata (`pyproject.toml` using hatchling) and documentation (`README.md`) describing installation, usage, environment configuration, and package structure. It is isolated in the current dependency graph, indicating it is distributed as a standalone package rather than imported directly from sibling modules in this repository.

## Public surface

- `reinvention-ai-kafka`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `event-library/README.md` | This README file documents the reinvention-ai-kafka package, a reusable Kafka producer library de… | `reinvention-ai-kafka` |
| `event-library/pyproject.toml` | Defines the Python package metadata and build configuration for the reinvention-ai-kafka library.… | `reinvention-ai-kafka` |

---

See also: [Modules index](index.md) — every module in this run.
