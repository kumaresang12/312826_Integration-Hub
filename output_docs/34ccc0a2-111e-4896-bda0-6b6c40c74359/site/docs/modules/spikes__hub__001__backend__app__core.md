# Module — `spikes/HUB-001/backend/app/core`

_Domain hint: `Backend service configuration for an MCP/Kafka-based integration hub (HUB-001 spike)`_

## Responsibility

Provides core application configuration for the backend service by exposing a `Settings` class that reads environment variables to configure MCP server URLs (ART, GenWizard, SynOps), Kafka bootstrap servers, schema registry, and feature flags. Serves as the centralized configuration layer for the backend app, though currently isolated with no tracked intra-project consumers in the dependency graph.

## Public surface

- `Settings`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-001/backend/app/core/__init__.py` | This is an empty __init__.py file that marks the 'core' directory as a Python package, allowing o… | — |
| `spikes/HUB-001/backend/app/core/config.py` | This file defines the application configuration settings for the backend service. It provides a S… | `Settings` |

---

See also: [Modules index](index.md) — every module in this run.
