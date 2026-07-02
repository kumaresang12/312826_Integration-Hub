# Module — `spikes/HUB-006/tests`

_Domain hint: `Enterprise integration security / SaaS connector authentication and governance`_

## Responsibility

Provides the integration and unit test suite for the HUB-006 security spike, exercising the end-to-end flow across the hub, gateway, audit, policy, vault, and shim components. Covers token exchange, policy enforcement, response/PII filtering, audit trail emission, and data residency, plus connector-specific validation for Salesforce (OAuth Password), ServiceNow (API key), and Zendesk (OAuth 2.0 JWT Bearer), and threat validation (SQL injection, XSS, path traversal, rate limiting, anomaly detection) in the auth shim. The module is isolated in the dependency graph (no fan-in/fan-out to other tracked modules) and functions as the verification harness for the spike.

## Public surface

- `TestTokenExchange`
- `TestPolicyEnforcement`
- `TestResponseFiltering`
- `TestAuditTrail`
- `TestResidency`
- `run_tests`
- `TestSalesforceOAuthPassword`
- `TestSalesforceAuditTrail`
- `TestSalesforceQueryOperations`
- `run_salesforce_tests`
- `TestServiceNowAPIKey`
- `TestServiceNowPIIFiltering`
- `TestServiceNowAuditTrail`
- `TestServiceNowConfiguration`
- `run_servicenow_tests`
- `TestThreatValidation`
- `TestZendeskOAuthJWT`
- `TestZendeskPIIFiltering`
- `TestZendeskAuditTrail`
- `TestZendeskJWTConfiguration`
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
| `spikes/HUB-006/tests/__init__.py` | This is an empty test package initializer file that marks the tests directory as a Python package… | — |
| `spikes/HUB-006/tests/test_hub_006.py` | This file contains comprehensive integration tests for the HUB-006 security spike, verifying toke… | `TestTokenExchange`, `TestPolicyEnforcement`, `TestResponseFiltering`, … (+3) |
| `spikes/HUB-006/tests/test_salesforce.py` | Test suite for the Salesforce connector, verifying OAuth Password authentication, PII filtering,… | `TestSalesforceOAuthPassword`, `TestSalesforceAuditTrail`, `TestSalesforceQueryOperations`, … (+1) |
| `spikes/HUB-006/tests/test_servicenow.py` | This file contains comprehensive integration tests for ServiceNow connector functionality, coveri… | `TestServiceNowAPIKey`, `TestServiceNowPIIFiltering`, `TestServiceNowAuditTrail`, … (+2) |
| `spikes/HUB-006/tests/test_threat_validation.py` | This test file validates threat detection and security validation capabilities of the authenticat… | `TestThreatValidation` |
| `spikes/HUB-006/tests/test_zendesk.py` | Comprehensive test suite for Zendesk connector integration, validating OAuth 2.0 JWT Bearer authe… | `TestZendeskOAuthJWT`, `TestZendeskPIIFiltering`, `TestZendeskAuditTrail`, … (+2) |

---

See also: [Modules index](index.md) — every module in this run.
