# Multi-tenant AI agent orchestration and workflow execution — an 'Integration Hub / Journey Builder' that plans, matches, and durably executes agentic journeys across LLM providers, MCP tools, and enterprise SaaS connectors (Salesforce, ServiceNow, Zendesk), with ITSM remediation and enterprise-knowledge chat as primary use cases Documentation — Dead-code candidates

Exported symbols (functions, methods, classes, interfaces) with **zero internal callers** *and* **zero references from any test file**. Conservative: we only flag symbols where both signals agree; a single test reference or single intra-module call removes the candidate.

Test files are detected by path pattern: anything under `tests/` or `test/`, anything ending in `_test.py`, `.test.{js,jsx,ts,tsx}`, or `Test.{js,jsx,ts,tsx}`, plus files starting with `test_`.

False positives are common for: framework entry points (FastAPI / Flask handlers — they're called by the framework, not by user code), ORM models (SQLAlchemy `declarative_base` registers them implicitly), and anything imported via reflection. Skim before deleting.

30 candidate(s) across 16 module(s).

## `spikes/HUB-001/backend/app/services`

| Kind | Symbol | Source |
|---|---|---|
| `class` | `ArtClient` | `spikes/HUB-001/backend/app/services/mcp_client.py:10` |
| `class` | `GenWizardClient` | `spikes/HUB-001/backend/app/services/mcp_client.py:41` |
| `class` | `SynOpsClient` | `spikes/HUB-001/backend/app/services/mcp_client.py:74` |
| `class` | `ToolActivity` | `spikes/HUB-001/backend/app/services/temporal_activities.py:201` |
| `class` | `ConnectorActivity` | `spikes/HUB-001/backend/app/services/temporal_activities.py:227` |
| `class` | `AggregateActivity` | `spikes/HUB-001/backend/app/services/temporal_activities.py:262` |
| `class` | `PlanExecutionWorkflow` | `spikes/HUB-001/backend/app/services/temporal_workflow.py:15` |

## `spikes/HUB-002/mcp-server`

| Kind | Symbol | Source |
|---|---|---|
| `class` | `SessionManager` | `spikes/HUB-002/mcp-server/session_manager.py:13` |

## `spikes/HUB-004`

| Kind | Symbol | Source |
|---|---|---|
| `class` | `KafkaConfig` | `spikes/HUB-004/config.py:8` |

## `spikes/HUB-006/audit`

| Kind | Symbol | Source |
|---|---|---|
| `class` | `AuditService` | `spikes/HUB-006/audit/audit_service.py:32` |

## `spikes/HUB-006/config`

| Kind | Symbol | Source |
|---|---|---|
| `class` | `ConfigManager` | `spikes/HUB-006/config/config_manager.py:11` |

## `spikes/HUB-006/connectors`

| Kind | Symbol | Source |
|---|---|---|
| `class` | `SalesforceConnector` | `spikes/HUB-006/connectors/salesforce_connector.py:13` |
| `class` | `ServiceNowConnector` | `spikes/HUB-006/connectors/servicenow_connector.py:11` |
| `class` | `ZendeskConnector` | `spikes/HUB-006/connectors/zendesk_connector.py:11` |

## `spikes/HUB-006/gateway`

| Kind | Symbol | Source |
|---|---|---|
| `class` | `ConnectorGateway` | `spikes/HUB-006/gateway/connector_gateway.py:13` |

## `spikes/HUB-006/hub`

| Kind | Symbol | Source |
|---|---|---|
| `class` | `IntegrationHub` | `spikes/HUB-006/hub/integration_hub.py:13` |

## `spikes/HUB-006/policy`

| Kind | Symbol | Source |
|---|---|---|
| `class` | `OPAPolicyEngine` | `spikes/HUB-006/policy/opa_engine.py:15` |

## `spikes/HUB-006/shim`

| Kind | Symbol | Source |
|---|---|---|
| `class` | `ThreatLevel` | `spikes/HUB-006/shim/threat_validator.py:21` |
| `class` | `ThreatValidator` | `spikes/HUB-006/shim/threat_validator.py:30` |

## `spikes/SHARED-001/regions`

| Kind | Symbol | Source |
|---|---|---|
| `class` | `APRegion` | `spikes/SHARED-001/regions/ap_region.py:8` |
| `class` | `EURegion` | `spikes/SHARED-001/regions/eu_region.py:8` |
| `class` | `USRegion` | `spikes/SHARED-001/regions/us_region.py:8` |

## `src/execution_service/executor`

| Kind | Symbol | Source |
|---|---|---|
| `class` | `HITLDetector` | `src/execution_service/executor/hitl_detector.py:202` |

## `src/execution_service/executor/temporal`

| Kind | Symbol | Source |
|---|---|---|
| `class` | `TemporalExecutionStreamHelper` | `src/execution_service/executor/temporal/stream_helper.py:73` |
| `class` | `JourneyExecutionWorkflow` | `src/execution_service/executor/temporal/workflow.py:57` |

## `src/reinvention_ai_integration_hub/agent_matching/a2a`

| Kind | Symbol | Source |
|---|---|---|
| `class` | `TaskRequirements` | `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_client_agent.py:76` |

## `src/reinvention_ai_integration_hub/helpers`

| Kind | Symbol | Source |
|---|---|---|
| `class` | `ClaudeSkillLoader` | `src/reinvention_ai_integration_hub/helpers/claude_skill_loader.py:169` |

## `src/reinvention_ai_integration_hub/services`

| Kind | Symbol | Source |
|---|---|---|
| `class` | `EvaluationService` | `src/reinvention_ai_integration_hub/services/evaluation_service.py:49` |
| `class` | `PlanningService` | `src/reinvention_ai_integration_hub/services/planning_service.py:36` |
| `class` | `SubskillClassifier` | `src/reinvention_ai_integration_hub/services/subskill_classifier.py:77` |
