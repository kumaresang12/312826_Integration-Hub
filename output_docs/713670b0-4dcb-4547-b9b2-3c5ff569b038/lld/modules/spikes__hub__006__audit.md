# Module — `spikes/HUB-006/audit` (LLD)

The `spikes/HUB-006/audit` module furnishes a self-contained audit logging capability for compliance-relevant events across the HUB-006 integration spike, capturing activity at system boundaries—hub, gateway, policy, shim, connector, secret access, and residency transitions. It exposes a clean public surface comprising `AuditService`, `AuditEventType`, and the `audit_service` package-level re-export through `__init__.py`, which acts as the sole entry point for consumers. The service handles persistence, querying, reporting, and verification workflows necessary to meet regulatory requirements.

With zero fan-in and zero fan-out, this module operates as an isolated leaf in the dependency graph: no other modules depend on it, and it depends on no sibling modules within the spike. While this isolation simplifies reasoning about side effects and coupling, it also signals that audit telemetry may not yet be wired into the broader system—responsibility for event emission still rests with upstream code paths. The absence of dependencies keeps the module reusable and testable in isolation, though integration points will need deliberate connection work before audit trails flow end-to-end.

For a full breakdown of the two files inside—including `audit_service.py` where the core implementation resides—consult the Codebase Guide entry for `spikes/HUB-006/audit`.

_Domain hint: `Compliance / audit logging for an integration hub`_

## Responsibility

Provides a centralized audit logging capability for the HUB-006 spike, capturing and persisting compliance-relevant events (hub, gateway, policy, shim, connector, secret access, residency) at system integration boundaries. Exposes querying, reporting, and verification functions to support regulatory compliance. The module is self-contained (isolated in the dependency graph) and re-exports its service through the package initializer as the public entry point.

## At a glance

| Dimension | Value |
|---|---|
| Files | 2 |
| Public surface | 3 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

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

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__006__audit.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
