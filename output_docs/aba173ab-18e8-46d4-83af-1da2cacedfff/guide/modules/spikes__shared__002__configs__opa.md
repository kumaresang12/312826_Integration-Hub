# Module — `spikes/SHARED-002/configs/opa`

_Domain hint: `authorization / access control policy configuration`_

## Responsibility

Provides the Open Policy Agent (OPA) authorization policy configuration for a local development environment. The `policy.rego` file defines an `allow` rule that unconditionally permits all requests, serving as a permissive baseline policy for spike/development scenarios where real authorization enforcement is not required. This module is isolated with no inter-module dependencies.

## Public surface

- `allow`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/SHARED-002/configs/opa/policy.rego` | Defines an Open Policy Agent (OPA) policy for authorization decisions in a local development envi… | `allow` |

---

See also: [Modules index](index.md) — every module in this run.
