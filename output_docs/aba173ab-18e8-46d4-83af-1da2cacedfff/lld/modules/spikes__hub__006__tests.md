# Module — `spikes/HUB-006/tests` (LLD)

The `spikes/HUB-006/tests` module serves as the integration and unit test suite for the HUB-006 enterprise security spike, orchestrating end-to-end validation across six collaborator modules: `hub`, `gateway`, `vault`, `policy`, `audit`, and `shim`. With zero fan-in and zero fan-out, this is a leaf module in the dependency graph—it exercises the spike's runtime components without being imported by them, ensuring test isolation and preventing test code from polluting production paths. The public surface exposes 21 test functions spanning cross-cutting concerns (`TestTokenExchange`, `TestPolicyEnforcement`, `TestAuditTrail`, `TestResidency`) and connector-specific flows (`TestSalesforceOAuthPassword`, `TestServiceNowAPIKey`, `TestServiceNowPIIFiltering`), demonstrating comprehensive coverage of the spike's identity federation, policy-driven governance, and SaaS integration capabilities.

The test suite decomposes into six files: `test_hub_006.py` for core hub integration scenarios, `test_threat_validation.py` for SQL injection, XSS, path traversal, and rate-limiting defenses, and three connector-specific files (`test_salesforce.py`, `test_servicenow.py`, `test_zendesk.py`) that validate OAuth password grant, API key authentication, and OAuth 2.0 JWT Bearer flows respectively. The collaborator list reflects the spike's modular architecture: tests depend on concrete implementations from `gateway` (routing), `vault` (secret management), `policy` (enforcement rules), and `audit` (event emission), ensuring that integration tests verify real behavior rather than mocked stubs.

For a file-by-file breakdown of the test suite's structure and coverage areas, see the **Codebase Guide** entry for `spikes/HUB-006/tests`.

_Domain hint: `Enterprise security / integration hub testing (identity federation, policy-driven data governance, and SaaS connectors like Salesforce, ServiceNow, Zendesk)`_

## Responsibility

Provides the integration and unit test suite for the HUB-006 security spike, validating end-to-end behavior across the hub, gateway, vault, policy, audit, and shim components. Tests cover token exchange, policy enforcement, response/PII filtering, audit trail emission, data residency, threat validation (SQL injection, XSS, path traversal, rate limiting), and connector-specific flows for Salesforce (OAuth password), ServiceNow (API key), and Zendesk (OAuth 2.0 JWT Bearer). The module is isolated in the dependency graph, indicating it is a leaf test package that exercises the spike's runtime modules without being imported by them.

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

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__006__tests.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
