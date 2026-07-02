# Module — `spikes/HUB-006/audit`

_Domain hint: `Compliance / audit logging for an Integration Hub`_

## Responsibility

Provides a centralized audit logging module for the Integration Hub system, capturing and reporting events at system boundaries for compliance and regulatory purposes. Exposes an `AuditService` and `AuditEventType` enum via the package's public interface. Currently isolated in the dependency graph with no known internal collaborators.

## Public surface

- `audit_service`
- `AuditService`
- `AuditEventType`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-006/audit/__init__.py` | This is an initialization file that serves as the public interface for the audit module. It re-ex… | `audit_service` |
| `spikes/HUB-006/audit/audit_service.py` | Provides a centralized audit service for the Integration Hub system that captures, tracks, and re… | `AuditEventType`, `AuditService` |

---

See also: [Modules index](index.md) — every module in this run.
