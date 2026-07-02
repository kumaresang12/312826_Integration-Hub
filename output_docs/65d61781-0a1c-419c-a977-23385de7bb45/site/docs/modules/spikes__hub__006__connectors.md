# Module — `spikes/HUB-006/connectors`

_Domain hint: `Enterprise SaaS integration / third-party CRM & ITSM connectors`_

## Responsibility

Provides mock third-party service connectors for the HUB-006 spike, simulating integrations with Salesforce (accounts, queries, contacts, leads), ServiceNow (incidents, change requests), and Zendesk (support tickets, users) enterprise systems. Each connector handles token/OAuth authentication, returns hardcoded mock data (including PII for testing), and emits audit events for request/response tracking. The package is self-contained (isolated in the graph) and exposes each connector submodule via its `__init__.py` as an aggregated entry point.

## Public surface

- `SalesforceConnector`
- `ServiceNowConnector`
- `ZendeskConnector`
- `salesforce_connector`
- `servicenow_connector`
- `zendesk_connector`

## Collaborators

- `audit`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-006/connectors/__init__.py` | This is a connectors package initialization file that aggregates and exposes connector modules fo… | `salesforce_connector`, `servicenow_connector`, `zendesk_connector` |
| `spikes/HUB-006/connectors/salesforce_connector.py` | This file provides a mock Salesforce connector that simulates Salesforce API operations (get acco… | `SalesforceConnector` |
| `spikes/HUB-006/connectors/servicenow_connector.py` | Mock connector implementation for ServiceNow ITSM operations that simulates incident and change r… | `ServiceNowConnector` |
| `spikes/HUB-006/connectors/zendesk_connector.py` | This file implements a mock Zendesk connector that simulates support ticket and user management o… | `ZendeskConnector` |

---

See also: [Modules index](index.md) — every module in this run.
