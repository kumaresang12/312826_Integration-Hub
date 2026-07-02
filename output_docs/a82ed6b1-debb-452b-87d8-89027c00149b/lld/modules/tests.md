# Module — `tests` (LLD)

The `tests` module serves as both the automated test suite and a shared testing infrastructure for the reinvention AI integration hub. It carries responsibility for validating chat completion endpoints (streaming, caching, Bedrock model support), agent registry CRUD operations, workflow matching, intent classification, ServiceNow client integration, Redis-based LLM caching, and control team event emission. With a fan-in of 3 and fan-out of 0, it acts as a leaf module—yet its public surface of 15 exported symbols reveals an unusual dual role: alongside the expected pytest fixtures and test classes (`TestMidJourneyIntentClassifier`, `TestRoutingDecisionTree`, `test_chat_completions_stream`), it exposes a production-like FastAPI application (`agent_registry_app`) and a server launcher script (`start_agent_registry_server`).

Three spike modules—`spikes/HUB-003`, `spikes/HUB-006`, and `spikes/SHARED-001`—depend on this test package, consuming test fixtures, harness code, and the standalone agent registry server for prototyping and smoke testing. This inverted dependency pattern (production spikes importing from a test module) increases coupling and signals that reusable test infrastructure may warrant extraction to a dedicated `test_support` or `dev_tools` module. The 22 files inside include `conftest.py` for pytest package discovery and a `test_caller_token_store.py` file that validates token management—critical for marketplace authentication workflows.

For the complete file listing and domain-specific test coverage map, consult the **Codebase Guide** entry for the `tests` module, which breaks down the 22 files by testing scope (unit, integration, fixture definitions).

_Domain hint: `Testing and QA for an AI agent integration/orchestration hub (chat completions, agent registry, workflow matching, ITSM/ServiceNow integration)`_

## Responsibility

Provides the automated test suite for the `reinvention_ai_integration_hub` project, covering unit and integration tests across chat completion endpoints (streaming, caching, Bedrock model support), agent registry operations, workflow matching, routing/intent classification, marketplace authentication, ServiceNow client integration, Redis-based LLM caching, control team event emission, and the core integration engine. It also exposes a standalone FastAPI `agent_registry_app` and launcher script used both for manual smoke testing and by spike modules (`spikes/HUB-003`, `spikes/HUB-006`, `spikes/SHARED-001`) that consume test fixtures and harness code from here. The package's `conftest.py` and `__init__.py` mark it as a discoverable pytest package.

## At a glance

| Dimension | Value |
|---|---|
| Files | 22 |
| Public surface | 15 symbol(s) |
| Collaborators | 3 |
| Fan-in | 3 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `agent_registry_app`
- `start_agent_registry_server`
- `test_agent_registry`
- `test_chat_completions_supported_models`
- `test_chat_completions_query`
- `test_chat_completions_stream`
- `extract_matching_payload`
- `TestMidJourneyIntentClassifier`
- `TestRoutingDecisionTree`
- `TestConversationFlowDetection`
- `TestHasWorkflowDetection`
- `test_get_incident`
- `test_get_comments`
- `test_search_knowledge_base`
- `test_list_incidents`

## Depended on by

_Modules that import from this one. Edits here ripple into each of them._

- [`spikes/HUB-003`](./spikes__hub__003.md)
- [`spikes/HUB-006`](./spikes__hub__006.md)
- [`spikes/SHARED-001`](./spikes__shared__001.md)

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `tests/__init__.py` | This is an empty test package initializer that marks the tests directory as a Python package, all… | — |
| `tests/agent_registry_app.py` | This file provides a FastAPI application that serves as an agent registry API, allowing retrieval… | `startup_event`, `root`, `health_check`, … (+12) |
| `tests/conftest.py` | This is a pytest configuration file (conftest.py) that provides shared fixtures and configuration… | — |
| `tests/start_agent_registry_server.py` | This file serves as an entry point script to start the agent registry server using uvicorn. It se… | — |
| `tests/test_agent_registry.py` | This test file validates the agent registry service functionality, verifying operations for retri… | `test_agent_registry` |
| `tests/test_caller_token_store.py` | This file tests the caller_token_store module, which manages storing and retrieving caller tokens… | — |
| `tests/test_chat_bedrock_models.py` | Tests the chat completions endpoint for supported AWS Bedrock Claude models by verifying that req… | `test_chat_completions_supported_models` |
| `tests/test_chat_cache_behavior.py` | Tests the caching behavior of chat completion endpoints, verifying cache hits/misses, semantic ma… | — |
| `tests/test_chat_query.py` | This test file validates the /v1/chat/completions endpoint by sending a chat query about France's… | `test_chat_completions_query` |
| `tests/test_chat_stream.py` | This file tests the streaming chat completions endpoint (/v1/chat/completions/stream) to ensure i… | `test_chat_completions_stream` |
| `tests/test_control_team_event_emitter.py` | This file contains comprehensive test cases for the control team event emitter module, verifying… | — |
| `tests/test_engine.py` | This file contains unit tests for the IntegrationEngine class, testing connection registration, r… | — |
| `tests/test_execution_marketplace_auth.py` | Tests the marketplace authentication module's ability to resolve and cache authentication headers… | — |
| `tests/test_itsm_agent_response.py` | This test file validates the ITSM Agent's ability to retrieve incident tickets with enriched cont… | `main` |
| `tests/test_manifest_transformer.py` | This test file validates the manifest transformation logic that converts marketplace agent manife… | — |
| `tests/test_payload_detection.py` | This test file provides utility functionality for extracting and validating JSON payloads from ch… | `extract_matching_payload` |
| `tests/test_redis_cache_keying.py` | Test suite for Redis-based LLM cache keying functionality, verifying semantic equivalence, cache… | — |
| `tests/test_routing_flow.py` | This test file verifies the routing logic for AI chat interactions, testing how requests are rout… | `_make_request`, `_request_with_workflow`, `_request_no_workflow`, … (+5) |
| `tests/test_servicenow_client.py` | Integration test file for ServiceNow client functionality, testing incident retrieval, comments f… | `_get_client`, `test_get_incident`, `test_get_comments`, … (+3) |
| `tests/test_servicenow_kb_search.py` | Test file that demonstrates querying ServiceNow API for knowledge articles, incidents, problems,… | `_client`, `main` |
| `tests/test_unified_routing.py` | This file contains comprehensive unit tests for the unified routing and conversation intent detec… | — |
| `tests/test_workflow_matching.py` | This test file validates the workflow matching functionality, including parsing workflow steps fr… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/tests.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
