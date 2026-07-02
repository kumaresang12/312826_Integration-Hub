# Module — `tests` (LLD)

The `tests` directory holds the automated test suite for the entire AI integration hub, covering both unit and integration scenarios across services, API endpoints, and external integrations. With a fan-in of 3 from spike modules `spikes/HUB-003`, `spikes/HUB-006`, and `spikes/SHARED-001`, this module acts as a shared validation harness for experimental features while maintaining zero outbound module dependencies. The public surface exposes 14 symbols including test fixtures (`app`, `startup_event`, `health_check`) and test functions (`test_agent_registry`, `test_chat_completions_query`, `test_chat_completions_stream`), alongside helper classes like `TestUnifiedRoutingResultProperties` and extraction utilities such as `extract_matching_payload`.

Despite being a test module, `tests` directly collaborates with production services—`agent_registry_service`, `workflow_matching_service`, `redis_llm_cache_service`, `conversation_intent_detector`, `journey_builder_service`, `conversation_builder_service`, and the `chat` router—rather than importing them through intermediate test doubles. This coupling suggests integration tests dominate the suite, validating end-to-end behavior at the cost of slower feedback cycles. Notably, the module includes a standalone FastAPI application (`agent_registry_app.py`) with its launcher (`start_agent_registry_server.py`), which appears designed for manual or live integration testing rather than automated runs.

The 22 files span test coverage for LLM caching logic, ServiceNow client interactions, ITSM agent A2A responses, marketplace authentication, manifest transformation, and Bedrock model support. For the full file inventory and per-file purpose statements, see the Codebase Guide entry for `tests`.

_Domain hint: `AI/agent orchestration and integration hub testing (agent registry, workflow-to-agent matching, chat completions with caching, and ITSM/ServiceNow integrations)`_

## Responsibility

Provides the automated test suite for the wider `reinvention_ai_integration_hub` project. Contains pytest-based unit and integration tests covering core services (agent registry, workflow matching, routing/flow detection, unified intent classification, Redis LLM cache keying, control team event emitter, integration engine), API endpoints (chat completions, streaming, Bedrock model support, cache behavior), external integrations (ServiceNow client, ITSM agent A2A responses, marketplace auth, manifest transformer), and a standalone FastAPI Agent Registry app (`agent_registry_app.py`) with its `start_agent_registry_server.py` launcher used for manual/integration testing. Consumed by the spike modules `spikes/HUB-003`, `spikes/HUB-006`, and `spikes/SHARED-001`, which reference these tests as validation harnesses for their respective features.

## At a glance

| Dimension | Value |
|---|---|
| Files | 22 |
| Public surface | 14 symbol(s) |
| Collaborators | 17 |
| Fan-in | 3 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `app`
- `test_agent_registry`
- `test_chat_completions_query`
- `test_chat_completions_stream`
- `test_chat_completions_supported_models`
- `extract_matching_payload`
- `TestUnifiedRoutingResultProperties`
- `TestValidateIntentForState`
- `TestClassifyUnifiedIntentLLMPath`
- `TestUnifiedIntentResultProperties`
- `startup_event`
- `health_check`
- `get_all_agents`
- `match_workflow`

## Depended on by

_Modules that import from this one. Edits here ripple into each of them._

- [`spikes/HUB-003`](./spikes__hub__003.md)
- [`spikes/HUB-006`](./spikes__hub__006.md)
- [`spikes/SHARED-001`](./spikes__shared__001.md)

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `tests/__init__.py` | This is an empty test package initialization file that marks the 'tests' directory as a Python pa… | — |
| `tests/agent_registry_app.py` | This file implements a FastAPI application that serves as an Agent Registry API, providing HTTP e… | `app`, `startup_event`, `root`, … (+13) |
| `tests/conftest.py` | This is a pytest configuration file (conftest.py) for the tests directory. It defines shared fixt… | — |
| `tests/start_agent_registry_server.py` | This file serves as an entry point to start the agent registry server using uvicorn. It sets up t… | — |
| `tests/test_agent_registry.py` | This test file validates the agent registry service functionality. It tests retrieval of agents b… | `test_agent_registry` |
| `tests/test_caller_token_store.py` | Test suite for the caller_token_store module that verifies Redis-based token storage, retrieval,… | — |
| `tests/test_chat_bedrock_models.py` | This test file validates that the chat completions endpoint correctly handles supported Amazon Be… | `test_chat_completions_supported_models` |
| `tests/test_chat_cache_behavior.py` | This test file validates chat completion caching behavior, including cache hits/misses for stream… | — |
| `tests/test_chat_query.py` | This file contains tests for the chat completions API endpoint. It verifies that the /v1/chat/com… | `test_chat_completions_query` |
| `tests/test_chat_stream.py` | This file tests the streaming chat completions endpoint by verifying that the /v1/chat/completion… | `test_chat_completions_stream` |
| `tests/test_control_team_event_emitter.py` | This file contains comprehensive unit tests for the control team event emitter module, verifying… | — |
| `tests/test_engine.py` | Test suite for the IntegrationEngine core component, verifying connection registration, retrieval… | — |
| `tests/test_execution_marketplace_auth.py` | Test suite for marketplace authentication functionality, verifying token handling, caching, and h… | — |
| `tests/test_itsm_agent_response.py` | This test file simulates an ITSM Orchestrator Agent call to retrieve ServiceNow incidents with re… | `main` |
| `tests/test_manifest_transformer.py` | This test file validates the manifest transformation logic that converts marketplace agent manife… | — |
| `tests/test_payload_detection.py` | This test file validates payload detection functionality, specifically testing the ability to ext… | `extract_matching_payload` |
| `tests/test_redis_cache_keying.py` | This test file validates the Redis-based LLM cache service's key generation, semantic text normal… | — |
| `tests/test_routing_flow.py` | This file contains comprehensive tests for the routing and flow detection logic in the chat compl… | — |
| `tests/test_servicenow_client.py` | This file is a test suite for ServiceNow API client functionality, providing integration tests th… | `_get_client`, `test_get_incident`, `test_get_comments`, … (+4) |
| `tests/test_servicenow_kb_search.py` | Test file that demonstrates ServiceNow API integration by searching for knowledge base articles,… | — |
| `tests/test_unified_routing.py` | This test file contains comprehensive unit tests for the unified routing system, verifying intent… | `_make_messages`, `TestUnifiedRoutingResultProperties`, `TestValidateIntentForState`, … (+2) |
| `tests/test_workflow_matching.py` | This test file verifies the workflow matching functionality, including parsing workflow steps fro… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/tests.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
