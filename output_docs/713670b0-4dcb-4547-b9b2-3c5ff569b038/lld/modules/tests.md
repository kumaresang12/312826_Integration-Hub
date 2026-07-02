# Module — `tests` (LLD)

The `tests` directory anchors the quality assurance surface for the reinvention AI integration hub, delivering a pytest harness that spans unit, integration, and live-server scenarios across agent registry, chat completions (streaming, caching, Bedrock model selection), routing/intent classification, ServiceNow ITSM workflows, and Redis-backed LLM cache keying. With a fan-in of three and zero dependencies, `tests` acts as a pure leaf module — three spike modules (`spikes/HUB-003`, `spikes/HUB-006`, `spikes/SHARED-001`) consume its fixtures and test harnesses, but `tests` itself imports no other module from the codebase, establishing a clean unidirectional testing boundary. Its public surface exports eleven symbols including `app` (the FastAPI agent registry application), `test_agent_registry`, streaming and query chat completion test cases, and `TestUnifiedRoutingResultProperties`, alongside utilities like `extract_matching_payload` and the `start_agent_registry_server.py` bootstrapper that lets spike authors run a live registry endpoint for manual verification.

Notably the module ships production-quality FastAPI code in `agent_registry_app.py` and a standalone server starter, blurring the line between test fixture and reusable micro-service — a pragmatic choice when spike modules need a consistent registry API without spinning up the full hub. The twenty-two files cover integration patterns (ServiceNow client, control team event emitter), caching mechanics (Redis LLM key generation), and intent classification flows, giving downstream modules a ready-made suite to validate their assumptions. For a complete file inventory and per-file purposes, consult the Codebase Guide entry for `tests`.

_Domain hint: `Testing and QA harness for an AI integration hub (agent registry, chat/LLM orchestration, ITSM/ServiceNow integration, routing)`_

## Responsibility

Provides the pytest-based test suite and testing utilities for the reinvention AI integration hub, covering unit tests, integration tests, and standalone test harnesses. Includes tests for the agent registry service, chat completions endpoints (streaming, caching, Bedrock models, query behavior), routing and intent classification flows, workflow matching, manifest transformation, Redis LLM cache keying, control team event emitter, integration engine, ServiceNow client/knowledge base integration, ITSM agent responses, caller token store, and marketplace authentication. Also ships a `agent_registry_app.py` FastAPI application and `start_agent_registry_server.py` bootstrapper used as a live test harness for the agent registry. Consumed by the spike modules `spikes/HUB-003`, `spikes/HUB-006`, and `spikes/SHARED-001`, which reuse or reference these test fixtures and harnesses.

## At a glance

| Dimension | Value |
|---|---|
| Files | 22 |
| Public surface | 11 symbol(s) |
| Collaborators | 3 |
| Fan-in | 3 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `app`
- `test_agent_registry`
- `test_chat_completions_supported_models`
- `test_chat_completions_query`
- `test_chat_completions_stream`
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
| `tests/__init__.py` | This is an empty Python package initializer file that marks the 'tests' directory as a Python pac… | — |
| `tests/agent_registry_app.py` | This file implements a FastAPI application that serves as an Agent Registry API, providing HTTP e… | `app`, `startup_event`, `root`, … (+13) |
| `tests/conftest.py` | This is a pytest configuration file (conftest.py) that provides shared fixtures and test setup fo… | — |
| `tests/start_agent_registry_server.py` | A standalone script that starts a uvicorn server for the agent registry application. It configure… | — |
| `tests/test_agent_registry.py` | This test file validates the agent registry service functionality, including retrieval of all age… | `test_agent_registry` |
| `tests/test_caller_token_store.py` | This file contains unit tests for the caller_token_store module, verifying storage, retrieval, an… | — |
| `tests/test_chat_bedrock_models.py` | Test file that verifies the chat completions API endpoint works correctly with supported AWS Bedr… | `test_chat_completions_supported_models` |
| `tests/test_chat_cache_behavior.py` | Test file that verifies caching behavior for chat completion endpoints, including cache hits/miss… | — |
| `tests/test_chat_query.py` | This test file validates the /v1/chat/completions endpoint by sending a chat completion request a… | `test_chat_completions_query` |
| `tests/test_chat_stream.py` | This test file validates the streaming chat completions endpoint (/v1/chat/completions/stream), e… | `test_chat_completions_stream` |
| `tests/test_control_team_event_emitter.py` | This test file validates the control team event emitter functionality, ensuring correct transform… | — |
| `tests/test_engine.py` | This file contains unit tests for the IntegrationEngine class, testing connection registration, r… | — |
| `tests/test_execution_marketplace_auth.py` | This file contains pytest test cases for the marketplace authentication module, verifying authent… | — |
| `tests/test_itsm_agent_response.py` | Integration test file that simulates an ITSM Orchestrator Agent call by retrieving a ServiceNow i… | `main` |
| `tests/test_manifest_transformer.py` | This test file validates the manifest transformer service that converts marketplace agent manifes… | — |
| `tests/test_payload_detection.py` | This test file contains utility functions for extracting and validating message payloads from cha… | `extract_matching_payload` |
| `tests/test_redis_cache_keying.py` | This file contains unit tests for Redis-based LLM cache keying functionality, verifying that sema… | — |
| `tests/test_routing_flow.py` | This file contains pytest tests that verify the routing decision logic in chat completion flows,… | — |
| `tests/test_servicenow_client.py` | This file contains integration tests for a ServiceNow client, testing API operations like fetchin… | `_get_client`, `test_get_incident`, `test_get_comments`, … (+3) |
| `tests/test_servicenow_kb_search.py` | Integration test file for ServiceNow Knowledge Base search functionality. Tests API calls to Serv… | `_client`, `main` |
| `tests/test_unified_routing.py` | This file contains comprehensive test suites for the unified routing system, validating intent cl… | `_make_messages`, `TestUnifiedRoutingResultProperties`, `TestValidateIntentForState`, … (+2) |
| `tests/test_workflow_matching.py` | This file contains unit tests for workflow matching functionality, testing the parsing of workflo… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/tests.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
