# Module — `spikes/HUB-006/connectors` (LLD)

The `spikes/HUB-006/connectors` module exposes three mock service connectors—`SalesforceConnector`, `ServiceNowConnector`, and `ZendeskConnector`—that simulate API operations for external SaaS and enterprise systems within a proof-of-concept integration hub. Each connector implements domain-specific methods (account/contact queries for Salesforce, incident/change-request retrieval for ServiceNow, ticket/user lookups for Zendesk) and returns sample data containing PII, reflecting the spike's focus on demonstrating data flows through a PII-aware platform. Token and JWT-based authentication stubs are present, and all connectors emit audit events via a shared `audit` collaborator, establishing a consistent side-effect surface for observability.

The module currently has zero fan-in and zero fan-out within the tracked dependency graph—no other modules import from it, nor does it depend on any modules beyond the external `audit` package. This isolation is typical for spike code where integration points have not yet been wired into a composition root or orchestration layer. The `__init__.py` aggregates the three connector classes into a unified public surface, making them available through a single package import, though no consumer modules currently take advantage of that surface.

For a detailed file-by-file breakdown—including `salesforce_connector.py`, `servicenow_connector.py`, and `zendesk_connector.py`—refer to the Codebase Guide entry for `spikes/HUB-006/connectors`.

_Domain hint: `Enterprise SaaS integration / CRM / ITSM / customer support connectors (POC for a data hub or PII-aware integration platform)`_

## Responsibility

Provides mock service connectors for external SaaS/enterprise systems (Salesforce CRM, ServiceNow ITSM, and Zendesk support) used in the HUB-006 spike/POC. Each connector simulates its respective API operations (queries, record retrieval, creation, updates) with sample data containing PII, and integrates token/JWT-based authentication and audit event emission. The package `__init__` aggregates the three connector classes into a unified import surface. The module is currently isolated in the dependency graph, with no other tracked modules importing from or being imported by it.

## At a glance

| Dimension | Value |
|---|---|
| Files | 4 |
| Public surface | 3 symbol(s) |
| Collaborators | 1 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `SalesforceConnector`
- `ServiceNowConnector`
- `ZendeskConnector`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-006/connectors/__init__.py` | This file serves as the connectors package initializer, aggregating imports from various service… | — |
| `spikes/HUB-006/connectors/salesforce_connector.py` | Provides a mock Salesforce connector that simulates Salesforce API operations (get account, query… | `SalesforceConnector` |
| `spikes/HUB-006/connectors/servicenow_connector.py` | Mock ServiceNow connector that simulates ITSM operations (incidents and change requests) with tok… | `ServiceNowConnector` |
| `spikes/HUB-006/connectors/zendesk_connector.py` | This file implements a mock Zendesk support ticket connector that simulates ticket and user opera… | `ZendeskConnector` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__006__connectors.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
