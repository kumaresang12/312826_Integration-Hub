# Module — `spikes/SHARED-002/configs/opa`

_Domain hint: `authorization / policy enforcement (development configuration)`_

## Responsibility

Provides the Open Policy Agent (OPA) policy configuration for the SHARED-002 spike environment. Contains a permissive `policy.rego` that unconditionally sets `allow` to true, intended for local development where authorization enforcement is bypassed. This module is isolated in the dependency graph and is consumed at runtime by an OPA agent rather than through code imports.

## Public surface

- `allow`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/SHARED-002/configs/opa/policy.rego` | Defines a simple Open Policy Agent (OPA) policy for local development that unconditionally allows… | `allow` |

---

See also: [Modules index](index.md) — every module in this run.
