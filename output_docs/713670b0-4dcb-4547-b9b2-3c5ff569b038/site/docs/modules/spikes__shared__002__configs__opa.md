# Module — `spikes/SHARED-002/configs/opa`

_Domain hint: `authorization / policy enforcement (dev environment configuration)`_

## Responsibility

Provides an Open Policy Agent (OPA) configuration for local development, defining a permissive Rego policy that unconditionally allows all requests. This module isolates authorization policy configuration from application code so OPA can enforce access decisions externally, with the current policy intentionally bypassing checks for dev environments.

## Public surface

- `allow`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/SHARED-002/configs/opa/policy.rego` | Defines an Open Policy Agent (OPA) policy for local development that unconditionally allows all i… | `allow` |

---

See also: [Modules index](index.md) — every module in this run.
