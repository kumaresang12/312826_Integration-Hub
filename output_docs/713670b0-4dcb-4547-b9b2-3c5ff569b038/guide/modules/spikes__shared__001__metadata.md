# Module — `spikes/SHARED-001/metadata`

_Domain hint: `Multi-tenant infrastructure / tenant metadata and region routing`_

## Responsibility

Provides a centralized metadata layer for a multi-tenant system, exposing tenant-to-region mappings and tenant configuration lookups. It composes tenant configuration data sourced from the `config` module to answer existence checks and region-assignment queries used elsewhere in the SHARED-001 spike.

## Public surface

- `GlobalMetadataStore`

## Collaborators

- `config`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/SHARED-001/metadata/__init__.py` | This is an empty package initializer file that marks the 'metadata' directory as a Python package… | — |
| `spikes/SHARED-001/metadata/global_metadata.py` | This file implements a global metadata store for managing tenant configurations and region mappin… | `GlobalMetadataStore` |

---

See also: [Modules index](index.md) — every module in this run.
