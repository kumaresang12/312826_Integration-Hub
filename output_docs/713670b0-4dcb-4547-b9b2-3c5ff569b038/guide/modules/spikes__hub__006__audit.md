# Module — `spikes/HUB-006/audit`

_Domain hint: `Compliance / audit logging for an integration hub`_

## Responsibility

Provides a centralized audit logging capability for the HUB-006 spike, capturing and persisting compliance-relevant events (hub, gateway, policy, shim, connector, secret access, residency) at system integration boundaries. Exposes querying, reporting, and verification functions to support regulatory compliance. The module is self-contained (isolated in the dependency graph) and re-exports its service through the package initializer as the public entry point.

## Public surface

- `audit_service`
- `AuditEventType`
- `AuditService`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-006/audit/__init__.py` | This file serves as the package initializer for the audit module, exposing the audit service func… | `audit_service` |
| `spikes/HUB-006/audit/audit_service.py` | This file implements a centralized audit service for tracking events at system boundaries in an i… | `AuditEventType`, `AuditService` |

---

See also: [Modules index](index.md) — every module in this run.
