# Module — `spikes/HUB-001/backend/app/core`

_Domain hint: `Backend application configuration / infrastructure for an MCP + Kafka integration hub`_

## Responsibility

Provides centralized application configuration for the HUB-001 backend spike. Exposes a `Settings` class that loads runtime parameters (MCP server URLs, Kafka integration settings) from environment variables with defaults, serving as the single source of truth for configuration across the app. Currently isolated with no intra-project consumers in the dependency graph.

## Public surface

- `Settings`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-001/backend/app/core/__init__.py` | This is an empty initialization file that marks the 'core' directory as a Python package, allowin… | — |
| `spikes/HUB-001/backend/app/core/config.py` | Defines centralized configuration settings for the backend application, including MCP server URLs… | `Settings` |

---

See also: [Modules index](index.md) — every module in this run.
