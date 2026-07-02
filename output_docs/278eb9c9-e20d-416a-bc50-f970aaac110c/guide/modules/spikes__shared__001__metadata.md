# Module — `spikes/SHARED-001/metadata`

_Domain hint: `Multi-tenant, multi-region metadata management (tenant configuration/routing infrastructure)`_

## Responsibility

Defines the global metadata store for tenant configuration data accessible across all regions. Exposes `GlobalMetadataStore` for retrieving, updating, and checking tenant configurations along with their associated regions. Depends on the `config` module (per the graph) to source tenant/region configuration definitions.

## Public surface

- `GlobalMetadataStore`

## Collaborators

- `config`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/SHARED-001/metadata/__init__.py` | This is an empty package initializer file that marks the 'metadata' directory as a Python package… | — |
| `spikes/SHARED-001/metadata/global_metadata.py` | This file implements a global metadata store responsible for managing tenant configuration data t… | `GlobalMetadataStore` |

---

See also: [Modules index](index.md) — every module in this run.
