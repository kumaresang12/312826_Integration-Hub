# Module — `spikes/SHARED-002/configs/opa`

_Domain hint: `Authorization / policy configuration`_

## Responsibility

Provides the Open Policy Agent (OPA) policy configuration for the SHARED-002 spike. Contains a single Rego policy file (`policy.rego`) that defines authorization rules; presently a permissive `allow` rule used for local development that grants access to all requests. This module is isolated in the dependency graph and is intended to be loaded by an OPA runtime rather than imported by other code modules.

## Public surface

- `allow`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/SHARED-002/configs/opa/policy.rego` | Defines an Open Policy Agent (OPA) policy for authorization decisions. Currently configured for l… | `allow` |

---

See also: [Modules index](index.md) — every module in this run.
