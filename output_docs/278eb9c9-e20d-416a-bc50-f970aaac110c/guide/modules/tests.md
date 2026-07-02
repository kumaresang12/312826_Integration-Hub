# Module — `tests`

_Domain hint: `Automated testing / QA for an AI integration and agent orchestration platform (chat completions, agent registry, workflow matching, ITSM/ServiceNow integrations)`_

> ⚠️ This module summary is **degraded** — produced without a real LLM response. Treat the responsibility line as a heuristic.

## Responsibility

Provides the test suite for the Reinvention AI Integration Hub, covering unit and integration tests across chat completions (streaming, non-streaming, cache behavior, Bedrock models), routing and intent classification, agent registry and workflow matching, ServiceNow client integration, ITSM agent responses, manifest transformation, execution marketplace authentication, caller token storage, Redis cache keying, control team event emission, and the core IntegrationEngine. Also hosts a standalone FastAPI `agent_registry_app` used for interactive/manual testing of the agent registry service, plus a launcher script `start_agent_registry_server.py`. Consumed by spike branches (`spikes/HUB-003`, `spikes/HUB-006`, `spikes/SHARED-001`) that reuse these fixtures and test utilities.

## Public surface

- `app`
- `test_agent_registry`
- `test_chat_completions_query`
- `test_chat_completions_stream`
- `test_chat_completions_supported_models`
- `extract_matching_payload`
- `FakeJourneyBuilderService`
- `FakeCacheService`
- `TestUnifiedRoutingResultProperties`
- `TestValidateIntentForState`
- `TestClassifyUnifiedIntentLLMPath`
- `TestUnifiedIntentResultProperties`
- `main`

## Collaborators

- `spikes/HUB-003`
- `spikes/HUB-006`
- `spikes/SHARED-001`
- `reinvention_ai_integration_hub.services.agent_registry_service`
- `reinvention_ai_integration_hub.services.workflow_matching_service`
- `reinvention_ai_integration_hub.services.journey_builder_service`
- `reinvention_ai_integration_hub.services.conversation_builder_service`
- `reinvention_ai_integration_hub.services.conversation_intent_detector`
- `reinvention_ai_integration_hub.services.redis_llm_cache_service`
- `reinvention_ai_integration_hub.routers.chat`
- `reinvention_ai_integration_hub.models.chat_completion`
- `reinvention_ai_integration_hub.models.agent_registry`
- `reinvention_ai_integration_hub.models.tenant_config`
- `reinvention_ai_integration_hub.models.types`
- `reinvention_ai_integration_hub.core.engine`
- `reinvention_ai_integration_hub.core.connection`
- `reinvention_ai_integration_hub.agent_matching.a2a.discovery_service`
- `reinvention_ai_integration_hub.agent_matching.llm_agent_matcher`
- `reinvention_ai_integration_hub.utils.control_team_event_emitter`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `tests/__init__.py` | This is an empty package initializer file that marks the 'tests' directory as a Python package, a… | — |
| `tests/agent_registry_app.py` | This file implements a FastAPI application for an Agent Registry service, providing REST endpoint… | `app`, `startup_event`, `root`, … (+13) |
| `tests/conftest.py` | This is a pytest configuration file (conftest.py) that defines shared fixtures, hooks, and config… | — |
| `tests/start_agent_registry_server.py` | Script to start the agent registry server using uvicorn. It configures the Python path to include… | — |
| `tests/test_agent_registry.py` | This test file validates the agent registry service functionality, including initialization, agen… | `test_agent_registry` |
| `tests/test_caller_token_store.py` | Test suite for the caller_token_store module, verifying storage, retrieval, deletion, and error h… | — |
| `tests/test_chat_bedrock_models.py` | Tests the chat completions endpoint for Bedrock Claude models, verifying that the API correctly h… | `test_chat_completions_supported_models` |
| `tests/test_chat_cache_behavior.py` | Test file that verifies chat cache behavior for both streaming and non-streaming chat completions… | `_completion`, `FakeJourneyBuilderService`, `FakeCacheService`, … (+17) |
| `tests/test_chat_query.py` | This test file validates the /v1/chat/completions API endpoint by sending a chat completion reque… | `test_chat_completions_query` |
| `tests/test_chat_stream.py` | This test file validates the streaming chat completions API endpoint (/v1/chat/completions/stream… | `test_chat_completions_stream` |
| `tests/test_control_team_event_emitter.py` | This file contains comprehensive unit tests for the control team event emitter module, verifying… | — |
| `tests/test_engine.py` | This file contains pytest test cases for the IntegrationEngine class, verifying connection regist… | — |
| `tests/test_execution_marketplace_auth.py` | Test suite for marketplace authentication functionality in execution contexts. Verifies that auth… | — |
| `tests/test_itsm_agent_response.py` | This test file validates the ITSM agent's response handling capabilities. It contains a main func… | `main` |
| `tests/test_manifest_transformer.py` | This test file validates the manifest transformer service that converts marketplace manifests int… | — |
| `tests/test_payload_detection.py` | This test file is responsible for testing payload detection functionality, specifically the extra… | `extract_matching_payload` |
| `tests/test_redis_cache_keying.py` | This test file validates Redis cache keying behavior for the LLM cache service, including semanti… | — |
| `tests/test_routing_flow.py` | This file contains comprehensive integration tests for the routing decision tree logic in the AI… | — |
| `tests/test_servicenow_client.py` | Test file for ServiceNow API client functionality, providing integration tests for incident retri… | `_get_client`, `test_get_incident`, `test_get_comments`, … (+4) |
| `tests/test_servicenow_kb_search.py` | Test file that demonstrates comprehensive searching of ServiceNow API for knowledge articles, inc… | `_client`, `main` |
| `tests/test_unified_routing.py` | This test file verifies the unified routing and intent classification logic for conversation hand… | `_make_messages`, `TestUnifiedRoutingResultProperties`, `TestValidateIntentForState`, … (+2) |
| `tests/test_workflow_matching.py` | This file contains pytest unit tests for workflow step parsing, agent matching data structures, a… | — |

---

See also: [Modules index](index.md) — every module in this run.
