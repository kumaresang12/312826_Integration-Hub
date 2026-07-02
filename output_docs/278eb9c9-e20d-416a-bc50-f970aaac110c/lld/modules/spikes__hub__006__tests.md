# Module — `spikes/HUB-006/tests` (LLD)

The `spikes/HUB-006/tests` module serves as the verification harness for the HUB-006 security spike, exercising token exchange, policy enforcement, PII filtering, audit trail emission, and data residency controls across six collaborators: `hub`, `gateway`, `audit`, `policy`, `vault`, and `shim`. With 21 exported test functions—including `TestTokenExchange`, `TestPolicyEnforcement`, `TestSalesforceOAuthPassword`, `TestServiceNowAPIKey`, and threat validation routines—the module provides both integration-level flows and connector-specific validation for Salesforce, ServiceNow, and Zendesk. Entry points like `run_tests` and `run_salesforce_tests` orchestrate the suite, while individual test cases in `test_hub_006.py`, `test_salesforce.py`, `test_servicenow.py`, `test_threat_validation.py`, and `test_zendesk.py` isolate authentication mechanisms, SQL injection/XSS/path traversal defenses, and rate limiting behavior.

The module exhibits zero fan-in and zero fan-out to other tracked modules, confirming its role as a leaf in the dependency graph with no upstream or downstream coupling outside the spike boundary. This isolation reflects the spike's experimental nature: the test suite consumes the six named collaborators but is not itself a dependency for production code or other test modules. The public surface is broad—covering core security flows, three SaaS connector implementations, and five threat validation scenarios—which mirrors the breadth of the spike's scope but also suggests the suite could be refactored into smaller, focused test modules if the spike graduates to a permanent feature.

For the complete file inventory and per-file purposes within `spikes/HUB-006/tests`, consult the **Codebase Guide** entry for this module.

_Domain hint: `Enterprise integration security / SaaS connector authentication and governance`_

## Responsibility

Provides the integration and unit test suite for the HUB-006 security spike, exercising the end-to-end flow across the hub, gateway, audit, policy, vault, and shim components. Covers token exchange, policy enforcement, response/PII filtering, audit trail emission, and data residency, plus connector-specific validation for Salesforce (OAuth Password), ServiceNow (API key), and Zendesk (OAuth 2.0 JWT Bearer), and threat validation (SQL injection, XSS, path traversal, rate limiting, anomaly detection) in the auth shim. The module is isolated in the dependency graph (no fan-in/fan-out to other tracked modules) and functions as the verification harness for the spike.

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
| `spikes/HUB-006/tests/__init__.py` | This is an empty test package initializer file that marks the tests directory as a Python package… | — |
| `spikes/HUB-006/tests/test_hub_006.py` | This file contains comprehensive integration tests for the HUB-006 security spike, verifying toke… | `TestTokenExchange`, `TestPolicyEnforcement`, `TestResponseFiltering`, … (+3) |
| `spikes/HUB-006/tests/test_salesforce.py` | Test suite for the Salesforce connector, verifying OAuth Password authentication, PII filtering,… | `TestSalesforceOAuthPassword`, `TestSalesforceAuditTrail`, `TestSalesforceQueryOperations`, … (+1) |
| `spikes/HUB-006/tests/test_servicenow.py` | This file contains comprehensive integration tests for ServiceNow connector functionality, coveri… | `TestServiceNowAPIKey`, `TestServiceNowPIIFiltering`, `TestServiceNowAuditTrail`, … (+2) |
| `spikes/HUB-006/tests/test_threat_validation.py` | This test file validates threat detection and security validation capabilities of the authenticat… | `TestThreatValidation` |
| `spikes/HUB-006/tests/test_zendesk.py` | Comprehensive test suite for Zendesk connector integration, validating OAuth 2.0 JWT Bearer authe… | `TestZendeskOAuthJWT`, `TestZendeskPIIFiltering`, `TestZendeskAuditTrail`, … (+2) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__006__tests.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
