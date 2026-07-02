# Module — `spikes/HUB-006/tests`

_Domain hint: `Enterprise security / integration hub testing (identity federation, policy-driven data governance, and SaaS connectors like Salesforce, ServiceNow, Zendesk)`_

## Responsibility

Provides the integration and unit test suite for the HUB-006 security spike, validating end-to-end behavior across the hub, gateway, vault, policy, audit, and shim components. Tests cover token exchange, policy enforcement, response/PII filtering, audit trail emission, data residency, threat validation (SQL injection, XSS, path traversal, rate limiting), and connector-specific flows for Salesforce (OAuth password), ServiceNow (API key), and Zendesk (OAuth 2.0 JWT Bearer). The module is isolated in the dependency graph, indicating it is a leaf test package that exercises the spike's runtime modules without being imported by them.

## Public surface

- `TestTokenExchange`
- `TestPolicyEnforcement`
- `TestResponseFiltering`
- `TestAuditTrail`
- `TestResidency`
- `TestSalesforceOAuthPassword`
- `TestSalesforceAuditTrail`
- `TestSalesforceQueryOperations`
- `TestServiceNowAPIKey`
- `TestServiceNowPIIFiltering`
- `TestServiceNowAuditTrail`
- `TestServiceNowConfiguration`
- `TestThreatValidation`
- `TestZendeskOAuthJWT`
- `TestZendeskPIIFiltering`
- `TestZendeskAuditTrail`
- `TestZendeskJWTConfiguration`
- `run_tests`
- `run_salesforce_tests`
- `run_servicenow_tests`
- `run_zendesk_tests`

## Collaborators

- `hub`
- `gateway`
- `vault`
- `policy`
- `audit`
- `shim`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-006/tests/__init__.py` | This is an empty Python package initializer file that marks the tests directory as a Python packa… | — |
| `spikes/HUB-006/tests/test_hub_006.py` | This file contains comprehensive integration tests for the HUB-006 security spike, validating tok… | `TestTokenExchange`, `TestPolicyEnforcement`, `TestResponseFiltering`, … (+3) |
| `spikes/HUB-006/tests/test_salesforce.py` | Integration test suite for Salesforce connector functionality, validating OAuth password authenti… | `TestSalesforceOAuthPassword`, `TestSalesforceAuditTrail`, `TestSalesforceQueryOperations`, … (+1) |
| `spikes/HUB-006/tests/test_servicenow.py` | Test suite for ServiceNow connector integration covering API key authentication, incident operati… | `TestServiceNowAPIKey`, `TestServiceNowPIIFiltering`, `TestServiceNowAuditTrail`, … (+2) |
| `spikes/HUB-006/tests/test_threat_validation.py` | This file contains comprehensive unit tests for threat validation functionality, testing detectio… | `TestThreatValidation` |
| `spikes/HUB-006/tests/test_zendesk.py` | Test file for Zendesk connector functionality, including OAuth 2.0 JWT Bearer authentication flow… | `TestZendeskOAuthJWT`, `TestZendeskPIIFiltering`, `TestZendeskAuditTrail`, … (+2) |

---

See also: [Modules index](index.md) — every module in this run.
