# Module — `spikes/HUB-006/tests` (LLD)

The `spikes/HUB-006/tests` module holds the validation suite for the HUB-006 security spike, exercising secure token exchange, OPA policy enforcement, PII detection and redaction, audit logging, data residency checks, and threat model scenarios including SQL injection, XSS, path traversal, rate limiting, and anomaly detection. It exports twenty-one test functions and test runners—`TestTokenExchange`, `TestPolicyEnforcement`, `TestAuditTrail`, `run_tests`, `TestSalesforceOAuthPassword`, `TestServiceNowAPIKey`, and others—that directly import sibling spike components (`hub`, `gateway`, `audit`, `policy`, `vault`, `shim`) to instantiate and verify their behaviors under controlled conditions.

The module shows zero fan-in and zero fan-out to the rest of the project, an isolation characteristic typical of a test harness confined to a spike directory: no production code depends on these test symbols, and the test code depends only on the spike's internal modules, not on the broader codebase. This quarantine ensures that experimental security validation does not leak coupling into stable layers. The six collaborators—`hub`, `gateway`, `audit`, `policy`, `vault`, `shim`—are all spike-local, reflecting the self-contained nature of the HUB-006 experiment. Files like `test_hub_006.py`, `test_salesforce.py`, `test_servicenow.py`, and `test_zendesk.py` cover both core security mechanisms and connector-specific integration paths (OAuth password flow for Salesforce, API key authentication for ServiceNow, OAuth 2.0 JWT Bearer for Zendesk), each verifying authentication, PII filtering, and audit trail emission.

For the full list of test files and their individual purposes, see the **Codebase Guide** entry for `spikes/HUB-006/tests`.

_Domain hint: `Security and compliance testing for enterprise integration hub (SaaS connectors: Salesforce, ServiceNow, Zendesk)`_

## Responsibility

Provides the unit test suite for the HUB-006 security spike, validating secure token exchange, OPA policy enforcement, PII detection/redaction, audit logging at boundaries, data residency checks, and threat validation (SQL injection, XSS, path traversal, rate limiting, anomaly detection). Also covers connector-specific integration tests for Salesforce (OAuth password), ServiceNow (API key), and Zendesk (OAuth 2.0 JWT Bearer), each verifying authentication, PII filtering, and audit trail emission. The module is isolated in the dependency graph with no fan-in/fan-out to other project modules — it consumes sibling spike components (`hub`, `gateway`, `audit`, `policy`, `vault`, `shim`) directly via imports.

## At a glance

| Dimension | Value |
|---|---|
| Files | 6 |
| Public surface | 21 symbol(s) |
| Collaborators | 6 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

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

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__006__tests.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
