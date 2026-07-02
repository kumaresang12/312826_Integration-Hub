# Module — `spikes/HUB-006/config`

_Domain hint: `Configuration management for API connector/integration hub`_

## Responsibility

Provides centralized configuration management for the HUB-006 spike, loading and validating JSON configuration files (connectors, filtering rules, JWKS settings) from a directory and exposing typed accessors for connector-specific settings such as authentication strategies, rate limits, and allowed operations. Currently isolated in the module dependency graph with no known internal consumers or dependencies.

## Public surface

- `ConfigManager`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-006/config/__init__.py` | This file serves as the package initializer for the config module, exposing the ConfigManager fro… | `ConfigManager` |
| `spikes/HUB-006/config/config_manager.py` | Provides centralized configuration management for connectors, filtering rules, and JWKS settings.… | `ConfigManager` |

---

See also: [Modules index](index.md) — every module in this run.
