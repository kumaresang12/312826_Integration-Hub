# Module — `spikes/HUB-006/connectors`

_Domain hint: `Enterprise SaaS integrations (CRM / ITSM / customer support) for a security-audited data hub POC`_

## Responsibility

Provides a unified package of mock external service connectors (Salesforce, ServiceNow, Zendesk) for the HUB-006 spike, aggregating them via `__init__.py` to offer a single import surface. Each connector simulates its respective third-party API (CRM, ITSM, support ticketing) with in-memory data stores, token-based authentication, security validation, and audit logging hooks — intended for POC/testing rather than real integration. The module is isolated in the current dependency graph, indicating it is a standalone integration layer likely consumed by higher-level orchestration code not captured here.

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
| `spikes/HUB-006/connectors/salesforce_connector.py` | This file implements a mock Salesforce connector for POC testing that simulates Salesforce API op… | `SalesforceConnector` |
| `spikes/HUB-006/connectors/servicenow_connector.py` | Mock ServiceNow connector that simulates ITSM operations (incidents and change requests) with aut… | `ServiceNowConnector` |
| `spikes/HUB-006/connectors/zendesk_connector.py` | Implements a mock Zendesk connector that simulates support ticket and user management operations… | `ZendeskConnector` |

---

See also: [Modules index](index.md) — every module in this run.
