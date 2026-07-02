# Module — `event-library`

_Domain hint: `Shared infrastructure library for Kafka-based event streaming`_

## Responsibility

Packages and distributes the `reinvention-ai-kafka` library — a reusable Kafka producer/event-handling utility intended to be consumed by other Reinvention AI modules. This directory contains only packaging and documentation artifacts (`README.md`, `pyproject.toml`) that declare metadata, dependencies (notably `kafka-python`), and installation/usage guidance. The module is isolated in the current dependency graph, meaning no in-repo modules currently import from or feed into it; it is meant to be published and consumed externally.

## Public surface

- `reinvention-ai-kafka`

## Collaborators

- `kafka-python`
- `setuptools`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `event-library/README.md` | Provides documentation for the reinvention-ai-kafka package, explaining how to install and use th… | — |
| `event-library/pyproject.toml` | Defines the Python package metadata, dependencies, and build configuration for the reinvention-ai… | — |

---

See also: [Modules index](index.md) — every module in this run.
