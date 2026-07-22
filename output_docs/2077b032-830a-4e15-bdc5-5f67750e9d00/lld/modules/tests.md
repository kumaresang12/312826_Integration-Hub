# Module — `tests` (LLD)

The `tests` module carries an unusual dual responsibility: it houses the complete test suite for the reinvention AI integration hub while also exporting production-adjacent fixtures and a standalone `agent_registry_app` that three spike modules (`spikes/HUB-003`, `spikes/HUB-006`, `spikes/SHARED-001`) depend on directly. This fan-in of 3 from experimental code back into the test directory represents a layering inversion—spikes reach down to consume `FakeJourneyBuilderService`, `FakeCacheService`, `app`, and `startup_event` from a module that should sit at the system's periphery. The public surface of 15 symbols reflects this conflation: some are pytest fixtures and test helpers (`extract_matching_payload`, `TestUnifiedRoutingResultProperties`), others are launchers and mock implementations repurposed by callers outside the test boundary.

Despite zero fan-out and no declared dependency modules, `tests` collaborates with 18 targets spanning services (`reinvention_ai_integration_hub.services.agent_registry_service`, `workflow_matching_service`, `conversation_builder_service`, `redis_llm_cache_service`), routers (`reinvention_ai_integration_hub.routers.chat`), and the spike modules that reciprocally import from it. This bidirectional coupling across 23 files makes the module both a test orchestrator and an unintended composition root for spike experimentation, complicating isolation when refactoring either production services or exploratory prototypes.

For the canonical file inventory and line-by-line breakdown of each test case and helper, consult the **Codebase Guide** entry for `tests`.

_Domain hint: `Automated testing / QA for an AI integration hub (agent registry, chat completions, workflow orchestration, ITSM integrations)`_

## Responsibility

Provides the test suite and test utilities for the reinvention_ai_integration_hub project, covering unit and integration tests across services (agent registry, workflow matching, chat completions, caching, routing, intent classification), integrations (ServiceNow client, marketplace auth, manifest transformer, ITSM agent), infrastructure (Redis cache keying, caller token store, control team event emitter), and API endpoints. Also hosts a standalone FastAPI `agent_registry_app` and a server-launcher script used to exercise the registry service end-to-end. Consumed by spike modules (`spikes/HUB-003`, `spikes/HUB-006`, `spikes/SHARED-001`) which reuse fixtures, helpers, or app scaffolding defined here.

## At a glance

| Dimension | Value |
|---|---|
| Files | 23 |
| Public surface | 15 symbol(s) |
| Collaborators | 18 |
| Fan-in | 3 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `app`
- `startup_event`
- `match_workflow`
- `test_agent_registry`
- `test_chat_completions_query`
- `test_chat_completions_stream`
- `test_chat_completions_supported_models`
- `FakeJourneyBuilderService`
- `FakeCacheService`
- `extract_matching_payload`
- `TestUnifiedRoutingResultProperties`
- `TestValidateIntentForState`
- `TestClassifyUnifiedIntentLLMPath`
- `TestUnifiedIntentResultProperties`
- `main`

## Depended on by

_Modules that import from this one. Edits here ripple into each of them._

- [`spikes/HUB-003`](./spikes__hub__003.md)
- [`spikes/HUB-006`](./spikes__hub__006.md)
- [`spikes/SHARED-001`](./spikes__shared__001.md)

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `tests/__init__.py` | This is an empty Python package initializer file for the tests directory. It marks the tests dire… | — |
| `tests/agent_registry_app.py` | This file implements a FastAPI application that provides a REST API for an Agent Registry service… | `app`, `startup_event`, `root`, … (+13) |
| `tests/conftest.py` | This is a pytest configuration file (conftest.py) that would typically contain shared fixtures, h… | — |
| `tests/start_agent_registry_server.py` | This file serves as an entry point script to start the agent registry server using uvicorn. It ha… | — |
| `tests/test_agent_registry.py` | This test file validates the agent registry service functionality, including retrieval of agents… | `test_agent_registry` |
| `tests/test_auth_decision_api.py` | This file contains unit tests for the authorization decision API functionality, testing various s… | — |
| `tests/test_caller_token_store.py` | This file contains pytest test cases for the caller_token_store module, verifying its ability to… | — |
| `tests/test_chat_bedrock_models.py` | Tests the chat completions endpoint for supported Bedrock Claude models, verifying that the API r… | `test_chat_completions_supported_models` |
| `tests/test_chat_cache_behavior.py` | Tests cache behavior for chat completion endpoints, including cache hits/misses, semantic caching… | `FakeJourneyBuilderService`, `FakeCacheService`, `test_non_stream_miss_then_hit`, … (+12) |
| `tests/test_chat_query.py` | This test file verifies the /v1/chat/completions API endpoint functionality by testing non-stream… | `test_chat_completions_query` |
| `tests/test_chat_stream.py` | This file tests the streaming chat completions endpoint (/v1/chat/completions/stream) by verifyin… | `test_chat_completions_stream` |
| `tests/test_control_team_event_emitter.py` | This file contains comprehensive unit tests for the control team event emitter module, testing ev… | — |
| `tests/test_engine.py` | This file contains unit tests for the IntegrationEngine class, verifying connection registration,… | — |
| `tests/test_execution_marketplace_auth.py` | This test file validates the authentication resolution logic for marketplace agents, including OA… | — |
| `tests/test_itsm_agent_response.py` | This test file simulates an ITSM Orchestrator Agent call to retrieve incident details with knowle… | `main` |
| `tests/test_manifest_transformer.py` | This test file validates the marketplace manifest transformation logic, including manifest valida… | — |
| `tests/test_payload_detection.py` | This test file contains utilities for extracting and validating JSON payloads from chat messages,… | `extract_matching_payload` |
| `tests/test_redis_cache_keying.py` | This test file validates the cache key generation and configuration resolution logic in RedisLlmC… | — |
| `tests/test_routing_flow.py` | This test file verifies the routing decision logic for chat completions, including intent classif… | — |
| `tests/test_servicenow_client.py` | Integration test suite for ServiceNow API client functionality, including incident retrieval, com… | `_get_client`, `test_get_incident`, `test_get_comments`, … (+3) |
| `tests/test_servicenow_kb_search.py` | This test file validates ServiceNow knowledge base search functionality by querying KB articles,… | `_client`, `main` |
| `tests/test_unified_routing.py` | This file contains comprehensive test suites for the unified routing and intent classification sy… | `_make_messages`, `TestUnifiedRoutingResultProperties`, `TestValidateIntentForState`, … (+2) |
| `tests/test_workflow_matching.py` | This file contains pytest tests for workflow matching functionality, validating the parsing of wo… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/tests.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
