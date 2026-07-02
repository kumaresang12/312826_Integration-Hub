# Module — `spikes/HUB-006/connectors`

_Domain hint: `Enterprise SaaS integration / connector hub (CRM, ITSM, customer support) — likely for data governance or PII-handling proof-of-concept`_

## Responsibility

Provides a unified package of mock external service connectors (Salesforce, ServiceNow, Zendesk) for a HUB-006 spike/proof-of-concept. Each connector simulates third-party API interactions — CRM operations, ITSM incidents/change requests, and support tickets — with token/JWT-based authentication, audit logging, and intentionally embedded PII/sensitive test data. The `__init__.py` aggregates the three connectors into a single import surface. The module is currently isolated in the dependency graph, suggesting it is a self-contained spike not yet wired into broader systems.

## Public surface

- `SalesforceConnector`
- `ServiceNowConnector`
- `ZendeskConnector`

## Collaborators

- `audit`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-006/connectors/__init__.py` | This file serves as the package initializer for the connectors module, aggregating imports from t… | — |
| `spikes/HUB-006/connectors/salesforce_connector.py` | This file implements a mock Salesforce connector that simulates API responses with test data incl… | `SalesforceConnector` |
| `spikes/HUB-006/connectors/servicenow_connector.py` | Provides a mock ServiceNow connector that simulates ITSM operations (incidents and change request… | `ServiceNowConnector` |
| `spikes/HUB-006/connectors/zendesk_connector.py` | Provides a mock Zendesk connector implementation that simulates support ticket and user operation… | `ZendeskConnector` |

---

See also: [Modules index](index.md) — every module in this run.
