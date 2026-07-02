# Module — `spikes/SHARED-001/metadata`

_Domain hint: `Multi-tenant / multi-region metadata management (shared infrastructure)`_

## Responsibility

Provides a global metadata store module for tenant configuration management across regions. It exposes centralized access to tenant-to-region mappings and related configuration, sourcing its initialization data from the `config` module's TENANT_REGION_MAPPING.

## Public surface

- `GlobalMetadataStore`

## Collaborators

- `config`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/SHARED-001/metadata/__init__.py` | This is an empty Python package initializer file that marks the 'metadata' directory as a Python… | — |
| `spikes/SHARED-001/metadata/global_metadata.py` | This file implements a global metadata store that manages tenant configuration data across all re… | `GlobalMetadataStore` |

---

See also: [Modules index](index.md) — every module in this run.
