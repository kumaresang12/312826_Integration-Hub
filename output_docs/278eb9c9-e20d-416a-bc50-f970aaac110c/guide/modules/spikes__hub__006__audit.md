# Module — `spikes/HUB-006/audit`

_Domain hint: `Compliance and audit logging`_

## Responsibility

Provides centralized audit logging capability for the HUB-006 spike, capturing compliance events at system boundaries and supporting compliance reporting and audit trail export for regulatory verification. This module is currently isolated with no inter-module dependencies, functioning as a self-contained audit service package.

## Public surface

- `AuditEventType`
- `AuditService`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-006/audit/__init__.py` | This file serves as the package initializer for the audit module, exposing the audit service func… | — |
| `spikes/HUB-006/audit/audit_service.py` | Provides centralized audit logging service for capturing and tracking compliance events at system… | `AuditEventType`, `AuditService` |

---

See also: [Modules index](index.md) — every module in this run.
