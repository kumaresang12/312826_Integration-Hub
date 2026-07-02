# Module — `spikes/SHARED-002/configs/opa`

_Domain hint: `authorization / policy enforcement (development configuration)`_

## Responsibility

Provides an Open Policy Agent (OPA) policy configuration for local development environments. Contains a single Rego policy file that unconditionally grants access via an `allow` rule, serving as a permissive stand-in for real authorization logic during development and testing. This module is isolated with no code dependencies and is consumed at runtime by an OPA server rather than imported by other modules.

## Public surface

- `allow`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/SHARED-002/configs/opa/policy.rego` | Defines an Open Policy Agent (OPA) policy file for local development that unconditionally allows… | `allow` |

---

See also: [Modules index](index.md) — every module in this run.
