# Module — `spikes/HUB-006/audit`

_Domain hint: `Security auditing / compliance logging for integration hub`_

## Responsibility

Provides a centralized audit logging subsystem for the HUB-006 spike, responsible for capturing, storing, and reporting security boundary events across the Integration Hub for regulatory compliance and threat tracking. The package exposes its functionality via `audit_service`, offering event type classification and a service interface to record auditable actions. It is currently isolated in the module graph, indicating it is a self-contained utility not yet wired into other modules.

## Public surface

- `AuditEventType`
- `AuditService`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-006/audit/__init__.py` | This file serves as the package initialization module for the audit component. It exposes the aud… | — |
| `spikes/HUB-006/audit/audit_service.py` | Provides a centralized audit service for capturing, storing, and reporting on security boundary e… | `AuditEventType`, `AuditService` |

---

See also: [Modules index](index.md) — every module in this run.
