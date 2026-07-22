# Module — `spikes/SHARED-001/metadata`

_Domain hint: `Multi-tenant / multi-region metadata management`_

## Responsibility

Provides a global metadata store package for managing tenant configurations across regions. It initializes tenant metadata from configuration data (sourced from the `config` module) and exposes operations for tenant existence checks, region lookups, and configuration updates.

## Public surface

- `GlobalMetadataStore`

## Collaborators

- `config`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/SHARED-001/metadata/__init__.py` | This is an empty __init__.py file that marks the 'metadata' directory as a Python package, allowi… | — |
| `spikes/SHARED-001/metadata/global_metadata.py` | Provides a global metadata store for managing tenant configurations across regions, including ten… | `GlobalMetadataStore` |

---

See also: [Modules index](index.md) — every module in this run.
