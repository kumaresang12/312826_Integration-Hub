# Module — `spikes/HUB-006/tests` (LLD)

The `spikes/HUB-006/tests` module serves as the top-level test harness for the HUB-006 security and compliance spike, exercising token exchange, OPA policy enforcement, PII filtering, audit trail completeness, data residency rules, and threat validation across SQL injection, XSS, path traversal, rate limiting, and anomaly detection scenarios. Its public surface exposes 21 test entry points—including `TestTokenExchange`, `TestPolicyEnforcement`, `TestAuditTrail`, `run_salesforce_tests`, and `TestServiceNowPIIFiltering`—that directly consume six internal collaborators: `hub`, `gateway`, `audit`, `policy`, `vault`, and `shim`. With zero fan-in and zero fan-out, this module is isolated in the inter-module dependency graph, meaning no other modules import it and it does not delegate to peer modules outside the spike.

The test suite spans connector-specific integrations for Salesforce (OAuth password flow), ServiceNow (API key authentication and incident queries), and Zendesk (OAuth 2.0 JWT Bearer), as well as cross-cutting security concerns validated in `test_hub_006.py` and `test_threat_validation.py`. Because the module imports production components directly rather than through stable interfaces, coupling is high and refactoring in `hub` or `gateway` will ripple into multiple test files. The isolated graph position confirms that this is a leaf test module with no downstream dependents, making it safe to evolve independently as long as the collaborator contracts remain stable.

For the full file listing and per-file purpose annotations, consult the Codebase Guide entry for `spikes/HUB-006/tests`.

_Domain hint: `Security, compliance, and integration testing for an enterprise SaaS connector hub (Salesforce/ServiceNow/Zendesk)`_

## Responsibility

Provides the unittest-based test suite for the HUB-006 security/compliance spike, exercising token exchange, OPA policy enforcement, PII filtering, audit trail completeness, data residency rules, threat validation (SQL injection, XSS, path traversal, rate limiting, anomaly detection), and connector integrations for Salesforce (OAuth password), ServiceNow (API key), and Zendesk (OAuth 2.0 JWT Bearer). The graph block indicates this module is isolated in the inter-module dependency graph, meaning it is not imported by other modules and consumes the spike's internal components (`hub`, `gateway`, `audit`, `policy`, `vault`, `shim`) directly as a top-level test harness.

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
| `spikes/HUB-006/tests/__init__.py` | This file marks the 'tests' directory as a Python package, allowing test modules within this dire… | — |
| `spikes/HUB-006/tests/test_hub_006.py` | This test file validates the security and compliance features of the HUB-006 spike, including tok… | `TestTokenExchange`, `TestPolicyEnforcement`, `TestResponseFiltering`, … (+3) |
| `spikes/HUB-006/tests/test_salesforce.py` | Test suite file for Salesforce connector functionality, including OAuth password authentication,… | `TestSalesforceOAuthPassword`, `TestSalesforceAuditTrail`, `TestSalesforceQueryOperations`, … (+1) |
| `spikes/HUB-006/tests/test_servicenow.py` | Test suite for ServiceNow connector integration, covering API key authentication, incident operat… | `TestServiceNowAPIKey`, `TestServiceNowPIIFiltering`, `TestServiceNowAuditTrail`, … (+2) |
| `spikes/HUB-006/tests/test_threat_validation.py` | This file contains comprehensive unit tests for threat validation functionality, including SQL in… | `TestThreatValidation` |
| `spikes/HUB-006/tests/test_zendesk.py` | Comprehensive test suite for Zendesk connector that validates OAuth 2.0 JWT Bearer authentication… | `TestZendeskOAuthJWT`, `TestZendeskPIIFiltering`, `TestZendeskAuditTrail`, … (+2) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__006__tests.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
