# Module — `tests`

_Domain hint: `Quality assurance / automated testing for an AI integration hub (agent registry, chat completions, workflow orchestration, and ITSM/ServiceNow integrations)`_

## Responsibility

Provides the pytest-based test suite for the reinvention_ai_integration_hub project, covering unit and integration tests across the agent registry, chat completions API (streaming, caching, Bedrock models, query flows), routing and intent detection, workflow matching, ServiceNow client and ITSM agent responses, manifest transformation, marketplace authentication, caller token storage, Redis LLM cache keying, control team event emission, and the core IntegrationEngine. It also bundles a runnable FastAPI harness (`agent_registry_app.py`) and launcher (`start_agent_registry_server.py`) used by tests and spikes. Consumed by the `spikes/HUB-003`, `spikes/HUB-006`, and `spikes/SHARED-001` modules as their validation and reference-implementation source.

## Public surface

- `agent_registry_app (FastAPI app with endpoints: root, health_check, get_all_agents, get_agent_by_id, get_hyperscalar_agents, get_framework_agents, create_agent, update_agent, delete_agent, deactivate_agent, activate_agent, get_cache_stats, invalidate_cache, match_workflow)`
- `test_agent_registry`
- `test_chat_completions_query`
- `test_chat_completions_stream`
- `test_get_incident`
- `test_get_comments`
- `test_search_knowledge_base`
- `test_list_incidents`
- `extract_matching_payload`
- `main`

## Collaborators

- `spikes/HUB-003`
- `spikes/HUB-006`
- `spikes/SHARED-001`
- `reinvention_ai_integration_hub.services.agent_registry_service`
- `reinvention_ai_integration_hub.services.workflow_matching_service`
- `reinvention_ai_integration_hub.services.redis_llm_cache_service`
- `reinvention_ai_integration_hub.services.journey_builder_service`
- `reinvention_ai_integration_hub.services.conversation_builder_service`
- `reinvention_ai_integration_hub.services.conversation_intent_detector`
- `reinvention_ai_integration_hub.agent_matching.llm_agent_matcher`
- `reinvention_ai_integration_hub.agent_matching.a2a.discovery_service`
- `reinvention_ai_integration_hub.core.engine`
- `reinvention_ai_integration_hub.routers.chat`
- `reinvention_ai_integration_hub.models.chat_completion`
- `reinvention_ai_integration_hub.models.agent_registry`
- `reinvention_ai_integration_hub.models.tenant_config`
- `reinvention_ai_integration_hub.utils.control_team_event_emitter`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `tests/__init__.py` | This is an empty Python package initializer file that marks the 'tests' directory as a Python pac… | — |
| `tests/agent_registry_app.py` | This file implements a FastAPI web service that provides a RESTful API for managing an agent regi… | `startup_event`, `root`, `health_check`, … (+12) |
| `tests/conftest.py` | This is a pytest configuration file (conftest.py) that serves as a central location for shared te… | — |
| `tests/start_agent_registry_server.py` | This file provides a script to start the agent registry server using uvicorn. It sets up the Pyth… | — |
| `tests/test_agent_registry.py` | This test file validates the agent registry service functionality, ensuring proper initialization… | `test_agent_registry` |
| `tests/test_caller_token_store.py` | Test suite for the caller token store module, verifying storage, retrieval, deletion, TTL handlin… | — |
| `tests/test_chat_bedrock_models.py` | Tests the chat completions API endpoint with AWS Bedrock Claude models to verify that supported m… | — |
| `tests/test_chat_cache_behavior.py` | Test file that verifies chat completion caching behavior, including cache hits/misses, semantic c… | — |
| `tests/test_chat_query.py` | This file contains tests for the chat completions query endpoint. It verifies that the non-stream… | `test_chat_completions_query` |
| `tests/test_chat_stream.py` | Tests the streaming functionality of the chat completions endpoint. Verifies that the streaming A… | `test_chat_completions_stream` |
| `tests/test_control_team_event_emitter.py` | This file contains unit tests for the control_team_event_emitter module, testing event emission,… | — |
| `tests/test_engine.py` | Test suite for the IntegrationEngine, verifying connection registration, retrieval, removal, and… | — |
| `tests/test_execution_marketplace_auth.py` | Tests the marketplace authentication module, verifying that it correctly resolves authentication… | — |
| `tests/test_itsm_agent_response.py` | This test file simulates an ITSM Orchestrator Agent call by retrieving an incident with its knowl… | `main` |
| `tests/test_manifest_transformer.py` | This file contains pytest unit tests for the manifest transformer module, testing validation, tra… | — |
| `tests/test_payload_detection.py` | This test file is responsible for testing payload detection functionality, specifically for extra… | `extract_matching_payload` |
| `tests/test_redis_cache_keying.py` | This test file validates Redis-based LLM cache keying behavior, including semantic equivalence de… | — |
| `tests/test_routing_flow.py` | This test file validates the routing logic that directs incoming chat requests to the appropriate… | — |
| `tests/test_servicenow_client.py` | Integration test file for ServiceNow client operations, providing test functions to validate API… | `test_get_incident`, `test_get_comments`, `test_search_knowledge_base`, … (+2) |
| `tests/test_servicenow_kb_search.py` | This test file demonstrates ServiceNow knowledge base search functionality by querying multiple S… | `_client`, `main` |
| `tests/test_unified_routing.py` | Test file for unified routing and conversation intent detection logic, verifying intent classific… | — |
| `tests/test_workflow_matching.py` | This test file validates workflow matching functionality, including parsing workflow payloads int… | — |

---

See also: [Modules index](index.md) — every module in this run.
