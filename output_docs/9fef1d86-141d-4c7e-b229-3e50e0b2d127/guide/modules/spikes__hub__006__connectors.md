# Module — `spikes/HUB-006/connectors`

_Domain hint: `Enterprise SaaS integration hub / third-party connector framework (CRM, ITSM, customer support)`_

## Responsibility

This module packages three mock enterprise SaaS connectors (Salesforce, ServiceNow, Zendesk) for the HUB-006 spike, providing a unified entry point for simulated third-party integrations. Each connector emulates its respective platform's API surface (CRM operations, ITSM incidents/change requests, support tickets/users) with hardcoded test data including PII, and enforces token-based authentication while emitting audit events for every operation. The module is isolated in the dependency graph, indicating it is a self-contained proof-of-concept scaffolding not yet wired into other components.

## Public surface

- `SalesforceConnector`
- `ServiceNowConnector`
- `ZendeskConnector`

## Collaborators

- `audit`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-006/connectors/__init__.py` | This is the connectors package initialization file that aggregates and exposes the three connecto… | `salesforce_connector`, `servicenow_connector`, `zendesk_connector` |
| `spikes/HUB-006/connectors/salesforce_connector.py` | Provides a mock Salesforce connector implementation that simulates Salesforce API operations (get… | `SalesforceConnector` |
| `spikes/HUB-006/connectors/servicenow_connector.py` | This file implements a mock ServiceNow connector that simulates ITSM operations (incidents and ch… | `ServiceNowConnector` |
| `spikes/HUB-006/connectors/zendesk_connector.py` | This file implements a mock Zendesk connector that simulates support ticket and user data operati… | `ZendeskConnector` |

---

See also: [Modules index](index.md) — every module in this run.
