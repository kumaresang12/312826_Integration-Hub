# Module — `event-library` (LLD)

The `event-library` module packages a standalone Kafka producer library (`reinvention-ai-kafka`) with Poetry-based build configuration and consumer-facing documentation. Its `pyproject.toml` pins `kafka-python` as the sole runtime dependency and declares Poetry Core as the build backend, while `README.md` provides installation instructions, initialization patterns, and environment-variable configuration for downstream consumers. This module exhibits zero fan-in and zero fan-out within the indexed repository—it neither depends on other modules nor serves any in-repo consumers, positioning it as a pure distributable artifact intended for external adoption.

The public surface exposes a single package identifier, `reinvention-ai-kafka`, which external projects install via Poetry or pip. The `README.md` outlines the module's internal layout (init, event sending, types) and usage examples, but no other modules in this codebase currently reference it. This isolation means the library evolves independently of the surrounding system, though it also signals that either the repo's service layers have not yet integrated the library or those integrations live in a separate deployment artifact.

For the complete file inventory and per-file purpose summaries within `event-library`, consult the **Codebase Guide** entry for this module.

_Domain hint: `Event streaming / Kafka messaging infrastructure`_

## Responsibility

Packages a reusable Kafka event-producer library (`reinvention-ai-kafka`) with build metadata and consumer-facing documentation. The `pyproject.toml` declares Poetry-based build configuration and pins the `kafka-python` runtime dependency, while the `README.md` documents installation, initialization, event-sending usage, environment-variable configuration, and the intended module layout (init, event sending, types). This module is isolated in the dependency graph — it stands alone as a distributable library with no in-repo consumers or dependencies indexed.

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
| `event-library/README.md` | This README file documents the reinvention-ai-kafka package, a reusable Kafka producer library. I… | — |
| `event-library/pyproject.toml` | Defines the build configuration, metadata, and dependencies for the reinvention-ai-kafka Python p… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/event__library.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
