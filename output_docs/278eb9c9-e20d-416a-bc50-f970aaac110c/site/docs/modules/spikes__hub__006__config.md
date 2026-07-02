# Module — `spikes/HUB-006/config`

_Domain hint: `Application configuration management for a connector/integration hub`_

## Responsibility

Provides centralized configuration management for the HUB-006 spike, loading and parsing JSON configuration files that define connectors, authentication strategies, filtering rules, and rate limits. The package exposes `config_manager` via its `__init__.py`, acting as a self-contained (isolated in the module graph) configuration layer intended to be consumed by other components of the spike.

## Public surface

- `config_manager`
- `ConfigManager`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-006/config/__init__.py` | This file serves as the package initializer for the config module, exposing the config_manager fu… | `config_manager` |
| `spikes/HUB-006/config/config_manager.py` | This file provides centralized configuration management for connectors, authentication strategies… | `ConfigManager` |

---

See also: [Modules index](index.md) — every module in this run.
