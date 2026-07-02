# Module — `spikes/HUB-006/config`

_Domain hint: `Connector configuration management (integration hub / API connectors)`_

## Responsibility

Provides centralized configuration management for connector settings within the HUB-006 spike, loading connector-specific configuration (authentication strategies, filtering rules, rate limits, JWKS settings) from JSON files and exposing a queryable interface via `ConfigManager`. The package `__init__` re-exports `config_manager` as the module's public entry point. This module is isolated in the current dependency graph with no known internal collaborators.

## Public surface

- `config_manager`
- `ConfigManager`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-006/config/__init__.py` | This file serves as the package initializer for the config module, exposing the config_manager fu… | `config_manager` |
| `spikes/HUB-006/config/config_manager.py` | This file provides centralized configuration management for connector settings, including authent… | `ConfigManager` |

---

See also: [Modules index](index.md) — every module in this run.
