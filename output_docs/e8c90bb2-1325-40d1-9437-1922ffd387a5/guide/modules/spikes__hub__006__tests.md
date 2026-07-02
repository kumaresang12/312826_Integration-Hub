# Module — `spikes/HUB-006/tests`

_Domain hint: `Enterprise integration security / API gateway testing for SaaS connectors (Salesforce, ServiceNow, Zendesk)`_

## Responsibility

Provides the unittest-based test suite for the HUB-006 spike, validating the security architecture across the Hub/Gateway/Shim layers. Covers token exchange isolation, OPA policy enforcement, PII/sensitive data filtering, audit trail logging, data residency enforcement, threat detection (SQL injection, XSS, path traversal, rate limiting), and connector-specific integrations for Salesforce (OAuth password), ServiceNow (API key), and Zendesk (OAuth 2.0 JWT Bearer). The module is isolated in the dependency graph, standalone verification for the spike.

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
- `audit`
- `policy`
- `vault`
- `shim`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-006/tests/__init__.py` | This is an empty package initializer file that marks the 'tests' directory as a Python package, a… | — |
| `spikes/HUB-006/tests/test_hub_006.py` | This test file validates the HUB-006 security architecture by testing token exchange (credentials… | `TestTokenExchange`, `TestPolicyEnforcement`, `TestResponseFiltering`, … (+3) |
| `spikes/HUB-006/tests/test_salesforce.py` | Test file for Salesforce connector integration covering OAuth authentication, PII filtering, audi… | `TestSalesforceOAuthPassword`, `TestSalesforceAuditTrail`, `TestSalesforceQueryOperations`, … (+1) |
| `spikes/HUB-006/tests/test_servicenow.py` | Integration test suite for ServiceNow connector covering API Key authentication, PII filtering, a… | `TestServiceNowAPIKey`, `TestServiceNowPIIFiltering`, `TestServiceNowAuditTrail`, … (+2) |
| `spikes/HUB-006/tests/test_threat_validation.py` | Test file for threat validation functionality, verifying detection of various security threats (S… | `TestThreatValidation` |
| `spikes/HUB-006/tests/test_zendesk.py` | Test file for validating Zendesk connector OAuth 2.0 JWT Bearer authentication flow, PII filterin… | `TestZendeskOAuthJWT`, `TestZendeskPIIFiltering`, `TestZendeskAuditTrail`, … (+2) |

---

See also: [Modules index](index.md) — every module in this run.
