# Module — `spikes/SHARED-001/metadata`

_Domain hint: `Multi-tenant / multi-region metadata management`_

## Responsibility

Provides a global metadata store for tenant configuration data, mapping tenants to their regions and holding configuration details in an in-memory structure. It sources configuration primitives from the `config` module and exposes them for use across regions in the SHARED-001 spike.

## Public surface

- `GlobalMetadataStore`

## Collaborators

- `config`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/SHARED-001/metadata/__init__.py` | This is an empty module initializer file that marks the 'metadata' directory as a Python package,… | — |
| `spikes/SHARED-001/metadata/global_metadata.py` | This file implements a global metadata store responsible for managing and providing access to ten… | `GlobalMetadataStore` |

---

See also: [Modules index](index.md) — every module in this run.
