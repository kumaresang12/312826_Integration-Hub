# Module — `spikes/HUB-006/tests`

_Domain hint: `Security and compliance testing for enterprise integration hub (SaaS connectors: Salesforce, ServiceNow, Zendesk)`_

## Responsibility

Provides the unit test suite for the HUB-006 security spike, validating secure token exchange, OPA policy enforcement, PII detection/redaction, audit logging at boundaries, data residency checks, and threat validation (SQL injection, XSS, path traversal, rate limiting, anomaly detection). Also covers connector-specific integration tests for Salesforce (OAuth password), ServiceNow (API key), and Zendesk (OAuth 2.0 JWT Bearer), each verifying authentication, PII filtering, and audit trail emission. The module is isolated in the dependency graph with no fan-in/fan-out to other project modules — it consumes sibling spike components (`hub`, `gateway`, `audit`, `policy`, `vault`, `shim`) directly via imports.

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
| `spikes/HUB-006/tests/__init__.py` | This is an empty test package initialization file that marks the tests directory as a Python pack… | — |
| `spikes/HUB-006/tests/test_hub_006.py` | This test file validates the HUB-006 spike's security features including token exchange without s… | `TestTokenExchange`, `TestPolicyEnforcement`, `TestResponseFiltering`, … (+3) |
| `spikes/HUB-006/tests/test_salesforce.py` | Contains comprehensive test suites for Salesforce connector functionality, including OAuth passwo… | `TestSalesforceOAuthPassword`, `TestSalesforceAuditTrail`, `TestSalesforceQueryOperations`, … (+1) |
| `spikes/HUB-006/tests/test_servicenow.py` | Test suite for ServiceNow connector integration, verifying API Key authentication, incident opera… | `TestServiceNowAPIKey`, `TestServiceNowPIIFiltering`, `TestServiceNowAuditTrail`, … (+2) |
| `spikes/HUB-006/tests/test_threat_validation.py` | This file contains comprehensive unit tests for threat model validation functionality, testing SQ… | `TestThreatValidation` |
| `spikes/HUB-006/tests/test_zendesk.py` | This file provides comprehensive test coverage for Zendesk connector functionality, including OAu… | `TestZendeskOAuthJWT`, `TestZendeskPIIFiltering`, `TestZendeskAuditTrail`, … (+2) |

---

See also: [Modules index](index.md) — every module in this run.
