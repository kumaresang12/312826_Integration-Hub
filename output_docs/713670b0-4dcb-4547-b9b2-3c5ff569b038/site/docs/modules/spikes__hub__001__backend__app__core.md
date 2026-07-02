# Module — `spikes/HUB-001/backend/app/core`

_Domain hint: `Backend application configuration / infrastructure`_

## Responsibility

Provides the core configuration package for the backend application, centralizing environment-driven settings (service URLs for ART/GenWizard/SynOps MCPs and Kafka connection parameters) via a `Settings` class. Currently isolated in the dependency graph with no known internal consumers or dependencies.

## Public surface

- `Settings`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-001/backend/app/core/__init__.py` | This is an empty __init__.py file that marks the 'core' directory as a Python package, allowing o… | — |
| `spikes/HUB-001/backend/app/core/config.py` | Provides centralized configuration management for the backend application by defining a Settings… | `Settings` |

---

See also: [Modules index](index.md) — every module in this run.
