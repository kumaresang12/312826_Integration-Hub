# Module — `spikes/HUB-006/connectors`

_Domain hint: `Enterprise SaaS integration / connector hub (CRM, ITSM, customer support)`_

## Responsibility

Provides mock enterprise SaaS connector implementations (Salesforce, ServiceNow, Zendesk) for the HUB-006 spike, simulating third-party API operations such as CRM queries, ITSM incident/change management, and support ticket handling. Each connector performs token-based authentication and emits audit events via a shared `audit` module, serving as scaffolding for POC/testing without hitting real external systems. The module is currently isolated in the dependency graph, indicating it stands alone as a spike prototype.

## Public surface

- `SalesforceConnector`
- `ServiceNowConnector`
- `ZendeskConnector`

## Collaborators

- `audit`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-006/connectors/__init__.py` | This is a package initialization file for the connectors module. It imports connector implementat… | `salesforce_connector`, `servicenow_connector`, `zendesk_connector` |
| `spikes/HUB-006/connectors/salesforce_connector.py` | Provides a mock Salesforce connector that simulates Salesforce API operations (account retrieval,… | `SalesforceConnector` |
| `spikes/HUB-006/connectors/servicenow_connector.py` | Provides a mock ServiceNow connector that simulates ITSM operations (incidents and change request… | `ServiceNowConnector` |
| `spikes/HUB-006/connectors/zendesk_connector.py` | This file implements a mock Zendesk connector that simulates support ticket and user management o… | `ZendeskConnector` |

---

See also: [Modules index](index.md) — every module in this run.
