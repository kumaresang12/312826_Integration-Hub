# Module — `spikes/HUB-006/connectors`

_Domain hint: `Enterprise SaaS integration / CRM / ITSM / customer support connectors (POC for a data hub or PII-aware integration platform)`_

## Responsibility

Provides mock service connectors for external SaaS/enterprise systems (Salesforce CRM, ServiceNow ITSM, and Zendesk support) used in the HUB-006 spike/POC. Each connector simulates its respective API operations (queries, record retrieval, creation, updates) with sample data containing PII, and integrates token/JWT-based authentication and audit event emission. The package `__init__` aggregates the three connector classes into a unified import surface. The module is currently isolated in the dependency graph, with no other tracked modules importing from or being imported by it.

## Public surface

- `SalesforceConnector`
- `ServiceNowConnector`
- `ZendeskConnector`

## Collaborators

- `audit`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-006/connectors/__init__.py` | This file serves as the connectors package initializer, aggregating imports from various service… | — |
| `spikes/HUB-006/connectors/salesforce_connector.py` | Provides a mock Salesforce connector that simulates Salesforce API operations (get account, query… | `SalesforceConnector` |
| `spikes/HUB-006/connectors/servicenow_connector.py` | Mock ServiceNow connector that simulates ITSM operations (incidents and change requests) with tok… | `ServiceNowConnector` |
| `spikes/HUB-006/connectors/zendesk_connector.py` | This file implements a mock Zendesk support ticket connector that simulates ticket and user opera… | `ZendeskConnector` |

---

See also: [Modules index](index.md) — every module in this run.
