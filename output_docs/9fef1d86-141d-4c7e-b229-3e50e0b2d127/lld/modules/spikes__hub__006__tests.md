# Module — `spikes/HUB-006/tests` (LLD)

The `spikes/HUB-006/tests` module serves as a standalone unittest suite verifying the security architecture of the HUB-006 spike, which implements enterprise SaaS connector gateway patterns for Salesforce, ServiceNow, and Zendesk. The module exhibits zero fan-in and zero fan-out, confirming its role as an isolated test harness that exercises collaborators (`hub`, `gateway`, `audit`, `policy`, `vault`, `shim`) without being part of the runtime dependency graph. This isolation is intentional for spike validation—tests import production modules but contribute no public surface to the system's operational code.

The public surface exposes 21 test functions covering critical security concerns: `TestTokenExchange` validates credential isolation through the `vault` and `gateway` layers, `TestPolicyEnforcement` exercises OPA policy decisions via the `policy` collaborator, and `TestResponseFiltering` confirms PII redaction before data leaves the gateway boundary. Connector-specific tests like `TestSalesforceOAuthPassword`, `TestServiceNowAPIKey`, and the Zendesk JWT Bearer flow in `test_zendesk.py` verify authentication protocol correctness, while `TestAuditTrail` ensures tamper-evident logging through the `audit` layer. The threat validation file (`test_threat_validation.py`) exercises SQL injection, XSS, path traversal detection, and rate-limiting enforcement at the gateway perimeter.

For the six files composing this suite and their individual verification scopes, consult the Codebase Guide entry for `spikes/HUB-006/tests`, which enumerates `test_hub_006.py`, `test_salesforce.py`, `test_servicenow.py`, `test_threat_validation.py`, and `test_zendesk.py` alongside their coverage boundaries.

_Domain hint: `Enterprise integration security / API gateway testing for SaaS connectors (Salesforce, ServiceNow, Zendesk)`_

## Responsibility

Provides the unittest-based test suite for the HUB-006 spike, validating the security architecture across the Hub/Gateway/Shim layers. Covers token exchange isolation, OPA policy enforcement, PII/sensitive data filtering, audit trail logging, data residency enforcement, threat detection (SQL injection, XSS, path traversal, rate limiting), and connector-specific integrations for Salesforce (OAuth password), ServiceNow (API key), and Zendesk (OAuth 2.0 JWT Bearer). The module is isolated in the dependency graph, standalone verification for the spike.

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
| `spikes/HUB-006/tests/__init__.py` | This is an empty package initializer file that marks the 'tests' directory as a Python package, a… | — |
| `spikes/HUB-006/tests/test_hub_006.py` | This test file validates the HUB-006 security architecture by testing token exchange (credentials… | `TestTokenExchange`, `TestPolicyEnforcement`, `TestResponseFiltering`, … (+3) |
| `spikes/HUB-006/tests/test_salesforce.py` | Test file for Salesforce connector integration covering OAuth authentication, PII filtering, audi… | `TestSalesforceOAuthPassword`, `TestSalesforceAuditTrail`, `TestSalesforceQueryOperations`, … (+1) |
| `spikes/HUB-006/tests/test_servicenow.py` | Integration test suite for ServiceNow connector covering API Key authentication, PII filtering, a… | `TestServiceNowAPIKey`, `TestServiceNowPIIFiltering`, `TestServiceNowAuditTrail`, … (+2) |
| `spikes/HUB-006/tests/test_threat_validation.py` | Test file for threat validation functionality, verifying detection of various security threats (S… | `TestThreatValidation` |
| `spikes/HUB-006/tests/test_zendesk.py` | Test file for validating Zendesk connector OAuth 2.0 JWT Bearer authentication flow, PII filterin… | `TestZendeskOAuthJWT`, `TestZendeskPIIFiltering`, `TestZendeskAuditTrail`, … (+2) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__006__tests.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
