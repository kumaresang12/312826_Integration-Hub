# Module — `tests` (LLD)

The `tests` module sits at 22 files with zero fan-out and fan-in of 3, making it a pure leaf in the dependency graph—three spike modules (`spikes/HUB-003`, `spikes/HUB-006`, `spikes/SHARED-001`) depend on it, likely importing test fixtures or mock services. With no public surface and no collaborators, the module exports no symbols for production code, which is architecturally correct for a test harness but creates an asymmetry: upstream modules are reaching in rather than consuming a well-defined interface. The presence of `agent_registry_app.py` and `start_agent_registry_server.py` alongside standard pytest infrastructure (`conftest.py`, `test_agent_registry.py`, `test_caller_token_store.py`) suggests the module doubles as both a test suite and a standalone service host for integration testing.

This dual responsibility—passive pytest fixtures and active FastAPI server—explains the inbound dependencies from spikes without a corresponding public surface: the dependents may be importing the registry app directly or relying on shared test utilities that never formalized into exports. The module's lack of declared responsibility and empty `__init__.py` reinforce that it was not designed as a reusable package, yet the fan-in pattern indicates it has evolved into one. For engineers navigating cross-module test dependencies, the absence of a public surface means spelunking individual files rather than consulting an API contract.

For file-level detail on the 22 test modules and supporting scripts, see the **Codebase Guide** entry for `tests`.

## Responsibility

(no responsibility returned)

## At a glance

| Dimension | Value |
|---|---|
| Files | 22 |
| Public surface | 0 symbol(s) |
| Collaborators | 0 |
| Fan-in | 3 module(s) |
| Fan-out | 0 module(s) |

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
| `tests/test_caller_token_store.py` | Test suite for the caller_token_store module that verifies storing, retrieving, and deleting call… | — |
| `tests/test_chat_bedrock_models.py` | Tests the chat completions endpoint for supported Bedrock Claude models, verifying that the API r… | `test_chat_completions_supported_models` |
| `tests/test_chat_cache_behavior.py` | Tests cache behavior for chat completion endpoints, including cache hits/misses, semantic caching… | `FakeJourneyBuilderService`, `FakeCacheService`, `test_non_stream_miss_then_hit`, … (+12) |
| `tests/test_chat_query.py` | This test file verifies the /v1/chat/completions API endpoint functionality by testing non-stream… | `test_chat_completions_query` |
| `tests/test_chat_stream.py` | This file tests the streaming chat completions endpoint (/v1/chat/completions/stream) by verifyin… | `test_chat_completions_stream` |
| `tests/test_control_team_event_emitter.py` | This file contains comprehensive unit tests for the control team event emitter module, testing ev… | — |
| `tests/test_engine.py` | This file contains unit tests for the IntegrationEngine class, verifying connection registration,… | — |
| `tests/test_execution_marketplace_auth.py` | Tests the marketplace authentication functionality, specifically testing authentication type mapp… | — |
| `tests/test_itsm_agent_response.py` | This test file simulates an ITSM Orchestrator Agent call to retrieve incident details with knowle… | `main` |
| `tests/test_manifest_transformer.py` | Contains comprehensive unit tests for the manifest transformer module, which validates and transf… | — |
| `tests/test_payload_detection.py` | This test file contains utilities for extracting and validating JSON payloads from chat messages,… | `extract_matching_payload` |
| `tests/test_redis_cache_keying.py` | This test file validates the cache key generation and configuration resolution logic in RedisLlmC… | — |
| `tests/test_routing_flow.py` | This test file verifies the routing decision logic for chat completions, including intent classif… | — |
| `tests/test_servicenow_client.py` | Integration test suite for ServiceNow API client functionality, including incident retrieval, com… | `_get_client`, `test_get_incident`, `test_get_comments`, … (+3) |
| `tests/test_servicenow_kb_search.py` | This test file validates ServiceNow knowledge base search functionality by querying KB articles,… | `_client`, `main` |
| `tests/test_unified_routing.py` | This file contains comprehensive test suites for the unified routing and intent classification sy… | `_make_messages`, `TestUnifiedRoutingResultProperties`, `TestValidateIntentForState`, … (+2) |
| `tests/test_workflow_matching.py` | This file contains pytest tests for workflow matching functionality, validating the parsing of wo… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/tests.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
