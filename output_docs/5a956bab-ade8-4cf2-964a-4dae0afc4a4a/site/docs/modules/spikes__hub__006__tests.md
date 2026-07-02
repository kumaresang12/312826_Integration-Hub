# Module — `spikes/HUB-006/tests`

_Domain hint: `Integration security testing for a SaaS connector hub (identity/token exchange, policy, audit, and PII filtering across Salesforce/ServiceNow/Zendesk)`_

## Responsibility

Provides the comprehensive test suite for the HUB-006 spike, validating end-to-end behavior of the Hub-Gateway-Shim architecture including secure token exchange, policy enforcement, response filtering, audit logging, data residency, and threat validation. Contains connector-specific integration tests for Salesforce (OAuth Password), ServiceNow (API Key), and Zendesk (OAuth 2.0 JWT Bearer), each exercising authentication flows, CRUD/query operations, PII filtering, and audit trail correctness. The module is isolated in the dependency graph (no fan-in/fan-out), consistent with being a spike-local test harness that imports the spike's `hub`, `gateway`, `audit`, `policy`, `vault`, and `shim` components directly.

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
- `shim.auth_shim`
- `shim.threat_validator`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-006/tests/__init__.py` | This is an empty test package initializer file that marks the 'tests' directory as a Python packa… | — |
| `spikes/HUB-006/tests/test_hub_006.py` | Comprehensive test suite for HUB-006 spike that verifies secure token exchange, policy enforcemen… | `TestTokenExchange`, `TestPolicyEnforcement`, `TestResponseFiltering`, … (+3) |
| `spikes/HUB-006/tests/test_salesforce.py` | Integration test suite for Salesforce connector covering OAuth Password authentication, API opera… | `TestSalesforceOAuthPassword`, `TestSalesforceAuditTrail`, `TestSalesforceQueryOperations`, … (+1) |
| `spikes/HUB-006/tests/test_servicenow.py` | Comprehensive test file for ServiceNow connector integration, covering API key authentication, in… | `TestServiceNowAPIKey`, `TestServiceNowPIIFiltering`, `TestServiceNowAuditTrail`, … (+2) |
| `spikes/HUB-006/tests/test_threat_validation.py` | This file contains unit tests for the threat validation system, verifying that various security t… | `TestThreatValidation` |
| `spikes/HUB-006/tests/test_zendesk.py` | Comprehensive test suite for Zendesk OAuth 2.0 JWT Bearer authentication flow, including token ge… | `TestZendeskOAuthJWT`, `TestZendeskPIIFiltering`, `TestZendeskAuditTrail`, … (+2) |

---

See also: [Modules index](index.md) — every module in this run.
