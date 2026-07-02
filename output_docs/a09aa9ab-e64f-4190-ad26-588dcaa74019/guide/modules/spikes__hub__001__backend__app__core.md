# Module — `spikes/HUB-001/backend/app/core`

_Domain hint: `Application configuration / infrastructure settings for a backend hub integrating MCP services, Kafka, and a schema registry`_

## Responsibility

Provides centralized application configuration for the HUB-001 backend spike. Exposes a `Settings` class that reads environment variables (with defaults) for backend URLs, MCP service endpoints, Kafka bootstrap servers, and schema registry URL, giving other parts of the app a single place to obtain runtime configuration. Currently isolated in the dependency graph with no known internal collaborators.

## Public surface

- `Settings`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-001/backend/app/core/__init__.py` | This is an empty __init__.py file that marks the 'core' directory as a Python package, allowing o… | — |
| `spikes/HUB-001/backend/app/core/config.py` | Defines the application configuration settings class that manages backend URLs, MCP service endpo… | `Settings` |

---

See also: [Modules index](index.md) — every module in this run.
