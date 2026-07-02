# Module — `spikes/HUB-006/audit`

_Domain hint: `Security & compliance auditing`_

## Responsibility

Provides an audit logging subsystem for capturing, storing, analyzing, and reporting security and compliance events at system boundaries. Exposes an `AuditService` (and `AuditEventType` enum) supporting event emission, retrieval, statistics, audit trail verification, evidence reporting, and JSON export across multiple tenants and regions. The module is currently isolated in the dependency graph (no fan-in or fan-out), suggesting it is a self-contained spike component.

## Public surface

- `audit_service`
- `AuditService`
- `AuditEventType`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-006/audit/__init__.py` | This is an initialization file for the audit package that exposes the audit service functionality… | `audit_service` |
| `spikes/HUB-006/audit/audit_service.py` | Provides a centralized audit service for capturing, storing, analyzing, and reporting security an… | `AuditEventType`, `AuditService` |

---

See also: [Modules index](index.md) — every module in this run.
