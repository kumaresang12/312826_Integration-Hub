# Module — `spikes/SHARED-001/metadata`

_Domain hint: `Multi-tenant / multi-region metadata management`_

## Responsibility

Provides a centralized metadata layer for the SHARED-001 spike, exposing a `GlobalMetadataStore` that tracks tenant configuration and tenant-to-region mappings across all regions. It supports tenant existence checks, region lookups, and configuration retrieval, drawing tenant/region definitions from the `config` module it depends on.

## Public surface

- `GlobalMetadataStore`

## Collaborators

- `config`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/SHARED-001/metadata/__init__.py` | This is an empty Python package initializer file that marks the metadata directory as a Python pa… | — |
| `spikes/SHARED-001/metadata/global_metadata.py` | This file implements a global metadata store that manages tenant configuration and region mapping… | `GlobalMetadataStore` |

---

See also: [Modules index](index.md) — every module in this run.
