# Module — `spikes/SHARED-001/metadata` (LLD)

The `spikes/SHARED-001/metadata` module serves as the centralized tenant configuration authority, exposing a single `GlobalMetadataStore` class that maps tenants to their assigned regions. This is a leaf module with fan-out of 1 and fan-in of 0—it depends solely on `config` for its `TENANT_REGION_MAPPING` initialization data, and no other module currently consumes it. The zero fan-in indicates that while the infrastructure is in place, no runtime code paths yet leverage this shared metadata layer.

The public surface is deliberately narrow: `GlobalMetadataStore` alone. This class encapsulates all tenant-to-region lookup logic, ensuring that region affinity decisions flow through a single point of control rather than scattering across the codebase. The dependency on `config` is appropriate for a metadata module—it sources static configuration but does not introduce side effects or runtime coupling to application-layer concerns.

For the complete file manifest—including `global_metadata.py` where `GlobalMetadataStore` resides—consult the Codebase Guide entry for `spikes/SHARED-001/metadata`.

_Domain hint: `Multi-tenant / multi-region metadata management (shared infrastructure)`_

## Responsibility

Provides a global metadata store module for tenant configuration management across regions. It exposes centralized access to tenant-to-region mappings and related configuration, sourcing its initialization data from the `config` module's TENANT_REGION_MAPPING.

## At a glance

| Dimension | Value |
|---|---|
| Files | 2 |
| Public surface | 1 symbol(s) |
| Collaborators | 1 |
| Fan-in | 0 module(s) |
| Fan-out | 1 module(s) |

## Public surface

- `GlobalMetadataStore`

## Depends on

_Modules this one imports from. These are the surfaces this module relies on._

- [`config`](./config.md)

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/SHARED-001/metadata/__init__.py` | This is an empty Python package initializer file that marks the 'metadata' directory as a Python… | — |
| `spikes/SHARED-001/metadata/global_metadata.py` | This file implements a global metadata store that manages tenant configuration data across all re… | `GlobalMetadataStore` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__shared__001__metadata.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
