# Module — `spikes/HUB-001/backend/app/core` (LLD)

The `spikes/HUB-001/backend/app/core` module serves as the composition root for application configuration, exporting a single `Settings` class that consolidates environment variable lookups for backend URLs, MCP service endpoints, Kafka bootstrap servers, and schema registry addresses. This centralizes runtime parameters in one discoverable location rather than scattering `.env` reads across domain and service layers. With zero fan-in and zero fan-out, the module is currently a leaf in the static dependency graph—no other tracked module imports from it, suggesting either that downstream code has not yet migrated to use `Settings` or that those consumers live outside the analyzed tree.

The public surface contains only `Settings`, defined in `config.py`. The absence of collaborators and dependents means this module can be refactored or relocated without coordination risk, but also signals that the configuration contract may not yet be wired into the rest of the spike. If `Settings` is intended to be the canonical source of truth for service discovery and broker addresses, verifying its actual call sites will clarify whether the zero fan-in reflects intentional staging or an incomplete integration.

For the two files that make up this module—including the package marker and the configuration class itself—consult the **Codebase Guide** entry for `spikes/HUB-001/backend/app/core`, which enumerates each file's purpose and degradation status.

_Domain hint: `Application configuration / infrastructure settings for a backend hub integrating MCP services, Kafka, and a schema registry`_

## Responsibility

Provides centralized application configuration for the HUB-001 backend spike. Exposes a `Settings` class that reads environment variables (with defaults) for backend URLs, MCP service endpoints, Kafka bootstrap servers, and schema registry URL, giving other parts of the app a single place to obtain runtime configuration. Currently isolated in the dependency graph with no known internal collaborators.

## At a glance

| Dimension | Value |
|---|---|
| Files | 2 |
| Public surface | 1 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `Settings`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-001/backend/app/core/__init__.py` | This is an empty __init__.py file that marks the 'core' directory as a Python package, allowing o… | — |
| `spikes/HUB-001/backend/app/core/config.py` | Defines the application configuration settings class that manages backend URLs, MCP service endpo… | `Settings` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__001__backend__app__core.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
