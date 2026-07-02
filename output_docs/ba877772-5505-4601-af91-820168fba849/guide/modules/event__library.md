# Module — `event-library`

_Domain hint: `Event streaming / Kafka messaging infrastructure`_

## Responsibility

Packages a reusable Kafka event-producer library (`reinvention-ai-kafka`) with build metadata and consumer-facing documentation. The `pyproject.toml` declares Poetry-based build configuration and pins the `kafka-python` runtime dependency, while the `README.md` documents installation, initialization, event-sending usage, environment-variable configuration, and the intended module layout (init, event sending, types). This module is isolated in the dependency graph — it stands alone as a distributable library with no in-repo consumers or dependencies indexed.

## Public surface

- `reinvention-ai-kafka`

## Collaborators

- `kafka-python`
- `poetry-core`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `event-library/README.md` | This README file documents the reinvention-ai-kafka package, a reusable Kafka producer library. I… | — |
| `event-library/pyproject.toml` | Defines the build configuration, metadata, and dependencies for the reinvention-ai-kafka Python p… | — |

---

See also: [Modules index](index.md) — every module in this run.
