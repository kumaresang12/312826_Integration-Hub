# Module — `spikes/HUB-006/tests` (LLD)

The `spikes/HUB-006/tests` module serves as the comprehensive integration test harness for the HUB-006 spike, validating end-to-end behavior across the hub, gateway, audit, policy, vault, and shim layers. Its responsibility centers on exercising secure token exchange (`TestTokenExchange`), policy enforcement (`TestPolicyEnforcement`), response filtering (`TestResponseFiltering`), audit trail correctness (`TestAuditTrail`), and data residency guarantees (`TestResidency`). With zero fan-in and zero fan-out, this module sits isolated in the dependency graph—a characteristic pattern for spike-local test suites that import production modules directly without being imported by them.

The public surface exposes twenty-one test entry points, including connector-specific suites: `TestSalesforceOAuthPassword` and `run_salesforce_tests` for Salesforce OAuth Password flows, `TestServiceNowAPIKey` and `TestServiceNowPIIFiltering` for ServiceNow API key authentication and PII scrubbing, and analogous fixtures for Zendesk OAuth 2.0 JWT Bearer. The eight collaborators—`hub`, `gateway`, `audit`, `policy`, `vault`, `shim`, `shim.auth_shim`, and `shim.threat_validator`—are production modules under test; the suite orchestrates them to verify CRUD operations, query handling, and audit logging in a realistic multi-tenant SaaS connector scenario. Files like `test_hub_006.py`, `test_salesforce.py`, `test_servicenow.py`, and `test_zendesk.py` partition coverage by architectural layer and connector type.

For the complete file manifest and per-file purposes within this module, consult the **Codebase Guide** entry for `spikes/HUB-006/tests`.

_Domain hint: `Integration security testing for a SaaS connector hub (identity/token exchange, policy, audit, and PII filtering across Salesforce/ServiceNow/Zendesk)`_

## Responsibility

Provides the comprehensive test suite for the HUB-006 spike, validating end-to-end behavior of the Hub-Gateway-Shim architecture including secure token exchange, policy enforcement, response filtering, audit logging, data residency, and threat validation. Contains connector-specific integration tests for Salesforce (OAuth Password), ServiceNow (API Key), and Zendesk (OAuth 2.0 JWT Bearer), each exercising authentication flows, CRUD/query operations, PII filtering, and audit trail correctness. The module is isolated in the dependency graph (no fan-in/fan-out), consistent with being a spike-local test harness that imports the spike's `hub`, `gateway`, `audit`, `policy`, `vault`, and `shim` components directly.

## At a glance

| Dimension | Value |
|---|---|
| Files | 6 |
| Public surface | 21 symbol(s) |
| Collaborators | 8 |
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
| `spikes/HUB-006/tests/__init__.py` | This is an empty test package initializer file that marks the 'tests' directory as a Python packa… | — |
| `spikes/HUB-006/tests/test_hub_006.py` | Comprehensive test suite for HUB-006 spike that verifies secure token exchange, policy enforcemen… | `TestTokenExchange`, `TestPolicyEnforcement`, `TestResponseFiltering`, … (+3) |
| `spikes/HUB-006/tests/test_salesforce.py` | Integration test suite for Salesforce connector covering OAuth Password authentication, API opera… | `TestSalesforceOAuthPassword`, `TestSalesforceAuditTrail`, `TestSalesforceQueryOperations`, … (+1) |
| `spikes/HUB-006/tests/test_servicenow.py` | Comprehensive test file for ServiceNow connector integration, covering API key authentication, in… | `TestServiceNowAPIKey`, `TestServiceNowPIIFiltering`, `TestServiceNowAuditTrail`, … (+2) |
| `spikes/HUB-006/tests/test_threat_validation.py` | This file contains unit tests for the threat validation system, verifying that various security t… | `TestThreatValidation` |
| `spikes/HUB-006/tests/test_zendesk.py` | Comprehensive test suite for Zendesk OAuth 2.0 JWT Bearer authentication flow, including token ge… | `TestZendeskOAuthJWT`, `TestZendeskPIIFiltering`, `TestZendeskAuditTrail`, … (+2) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__006__tests.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
