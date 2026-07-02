# Module — `spikes/HUB-006/connectors` (LLD)

The `spikes/HUB-006/connectors` module provides mock third-party service connectors for Salesforce, ServiceNow, and Zendesk, simulating enterprise CRM and ITSM integrations within a spike environment. Each connector—`SalesforceConnector`, `ServiceNowConnector`, and `ZendeskConnector`—handles OAuth token authentication, returns hardcoded mock data including PII for testing purposes, and emits audit events via the `audit` collaborator to track request and response activity. The module aggregates all three connector submodules through its `__init__.py`, exposing them as a unified entry point for consumers expecting a multi-tenant integration surface.

Critically, this module exhibits zero fan-in and zero fan-out within the dependency graph, signaling complete isolation from the rest of the codebase. No other modules depend on `connectors`, and it declares no module-level dependencies beyond the `audit` collaborator, which is used solely for event emission. This isolation is appropriate for spike code but implies that any production promotion will require deliberate wiring into composition roots and integration layers. The self-contained design keeps the mock logic cleanly separated from production flows, yet also means the public surface—comprising six exported symbols across three connector classes and their module aliases—currently has no consumers to validate its contracts.

For the full file inventory and structural details, consult the Codebase Guide entry for `spikes/HUB-006/connectors`, which enumerates `salesforce_connector.py`, `servicenow_connector.py`, `zendesk_connector.py`, and the aggregating `__init__.py`.

_Domain hint: `Enterprise SaaS integration / third-party CRM & ITSM connectors`_

## Responsibility

Provides mock third-party service connectors for the HUB-006 spike, simulating integrations with Salesforce (accounts, queries, contacts, leads), ServiceNow (incidents, change requests), and Zendesk (support tickets, users) enterprise systems. Each connector handles token/OAuth authentication, returns hardcoded mock data (including PII for testing), and emits audit events for request/response tracking. The package is self-contained (isolated in the graph) and exposes each connector submodule via its `__init__.py` as an aggregated entry point.

## At a glance

| Dimension | Value |
|---|---|
| Files | 4 |
| Public surface | 6 symbol(s) |
| Collaborators | 1 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `SalesforceConnector`
- `ServiceNowConnector`
- `ZendeskConnector`
- `salesforce_connector`
- `servicenow_connector`
- `zendesk_connector`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-006/connectors/__init__.py` | This is a connectors package initialization file that aggregates and exposes connector modules fo… | `salesforce_connector`, `servicenow_connector`, `zendesk_connector` |
| `spikes/HUB-006/connectors/salesforce_connector.py` | This file provides a mock Salesforce connector that simulates Salesforce API operations (get acco… | `SalesforceConnector` |
| `spikes/HUB-006/connectors/servicenow_connector.py` | Mock connector implementation for ServiceNow ITSM operations that simulates incident and change r… | `ServiceNowConnector` |
| `spikes/HUB-006/connectors/zendesk_connector.py` | This file implements a mock Zendesk connector that simulates support ticket and user management o… | `ZendeskConnector` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__006__connectors.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
