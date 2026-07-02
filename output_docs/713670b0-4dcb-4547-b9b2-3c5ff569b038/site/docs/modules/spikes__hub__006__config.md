# Module — `spikes/HUB-006/config`

_Domain hint: `Configuration management for a connector/integration hub`_

## Responsibility

Provides centralized configuration management for the HUB-006 spike, loading and querying JSON configuration files (connectors, filtering rules, authentication strategies, rate limits) from a directory. The package exposes `config_manager` via its `__init__.py` for consumers, though per the graph block it currently has no in-repo dependents or dependencies (isolated module).

## Public surface

- `ConfigManager`
- `config_manager`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-006/config/__init__.py` | This is a package initialization file that exposes the configuration management functionality. It… | `config_manager` |
| `spikes/HUB-006/config/config_manager.py` | Provides centralized configuration management for connectors, filtering rules, authentication str… | `ConfigManager` |

---

See also: [Modules index](index.md) — every module in this run.
