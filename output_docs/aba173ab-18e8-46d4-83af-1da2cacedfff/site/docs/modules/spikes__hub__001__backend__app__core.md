# Module — `spikes/HUB-001/backend/app/core`

_Domain hint: `Backend application configuration for an integration hub (MCP/Kafka-based service)`_

## Responsibility

Provides core application configuration infrastructure for the HUB-001 backend spike, exposing a `Settings` class that loads environment-driven parameters such as backend URLs, MCP endpoints, and Kafka connection details. Marked as isolated in the dependency graph, this module currently has no internal collaborators, but is structured to serve as a shared configuration source for other backend components.

## Public surface

- `Settings`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-001/backend/app/core/__init__.py` | This is an empty __init__.py file that marks the 'core' directory as a Python package, allowing m… | — |
| `spikes/HUB-001/backend/app/core/config.py` | This file defines the application configuration settings using a Settings class that loads backen… | `Settings` |

---

See also: [Modules index](index.md) — every module in this run.
