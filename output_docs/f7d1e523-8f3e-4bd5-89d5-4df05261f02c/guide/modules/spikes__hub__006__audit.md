# Module — `spikes/HUB-006/audit`

_Domain hint: `compliance/audit logging for a distributed integration hub`_

## Responsibility

Provides a centralized audit logging service for the HUB-006 spike, capturing and categorizing events across multiple system boundaries (hub, gateway, policy, shim, connector, secrets, residency) to support regulatory compliance, distributed tracing, and evidence generation. This module is currently isolated with no intra-project dependencies or consumers in the graph.

## Public surface

- `audit_service`
- `AuditEventType`
- `AuditService`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-006/audit/__init__.py` | This is an initialization file for the audit package that exposes the audit service functionality… | `audit_service` |
| `spikes/HUB-006/audit/audit_service.py` | This file provides a centralized audit service for capturing and analyzing events across all syst… | `AuditEventType`, `AuditService` |

---

See also: [Modules index](index.md) — every module in this run.
