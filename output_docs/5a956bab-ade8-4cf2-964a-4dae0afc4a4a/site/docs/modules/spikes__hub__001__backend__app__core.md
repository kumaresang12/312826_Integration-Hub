# Module — `spikes/HUB-001/backend/app/core`

_Domain hint: `Backend application configuration / infrastructure setup`_

## Responsibility

Provides the core configuration package for the backend application. It defines a `Settings` class that centralizes loading of environment variables, including backend service URLs, MCP server endpoints, and Kafka connection parameters, making them available to other parts of the application. Currently isolated in the dependency graph with no known internal consumers or dependencies.

## Public surface

- `Settings`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-001/backend/app/core/__init__.py` | This is an empty __init__.py file that marks the 'core' directory as a Python package, allowing i… | — |
| `spikes/HUB-001/backend/app/core/config.py` | Defines the application's configuration settings class that loads environment variables for backe… | `Settings` |

---

See also: [Modules index](index.md) — every module in this run.
