# Module — `spikes/SHARED-002/configs/opa`

_Domain hint: `authorization / policy enforcement (dev configuration)`_

## Responsibility

Provides an Open Policy Agent (OPA) Rego policy configuration for the SHARED-002 spike, defining a permissive `allow` rule that grants all authorization requests. Intended as a development-time stub for local environments where fine-grained authorization is not yet enforced. This module is isolated with no fan-in or fan-out dependencies within the codebase, and is consumed externally by an OPA runtime rather than imported by other code modules.

## Public surface

- `allow`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/SHARED-002/configs/opa/policy.rego` | Defines an OPA (Open Policy Agent) policy configuration for the SHARED-002 spike. This policy imp… | `allow` |

---

See also: [Modules index](index.md) — every module in this run.
