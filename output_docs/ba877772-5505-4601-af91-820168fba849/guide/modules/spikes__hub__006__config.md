# Module — `spikes/HUB-006/config`

_Domain hint: `API connector configuration / data governance (auth, PII, rate limiting)`_

## Responsibility

Provides centralized configuration management for API connectors within the HUB-006 spike, loading and parsing JSON configuration files that define authentication strategies, filtering rules, sensitive fields, PII patterns, and rate limits. The module is currently isolated in the dependency graph, indicating it is either a standalone spike component or not yet integrated with other modules.

## Public surface

- `ConfigManager`
- `config_manager`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-006/config/__init__.py` | This is a package initialization file that exposes the config management functionality. It import… | `config_manager` |
| `spikes/HUB-006/config/config_manager.py` | Provides centralized configuration management for API connectors, including authentication strate… | `ConfigManager` |

---

See also: [Modules index](index.md) — every module in this run.
