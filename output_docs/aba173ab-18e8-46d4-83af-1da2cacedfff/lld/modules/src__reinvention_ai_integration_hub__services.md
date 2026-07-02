# Module — `src/reinvention_ai_integration_hub/services` (LLD)

The `src/reinvention_ai_integration_hub/services` module implements the service layer for orchestrating AI-driven workflow journeys, composing RAG retrieval, LLM-based intent detection, agent matching, and execution lifecycle state machines. Its public surface exposes `AgentRegistryService` for cached agent lookups, `ContextBuilderService` for Enterprise Memory–based retrieval, `ConversationIntentDetector` for routing classification, and `ConversationSummarizer` for extracting critical conversation metadata—each accessed via factory functions like `get_agent_registry_service` and `get_context_builder_service`. The `JourneyBuilderService` acts as the central orchestrator, coordinating these capabilities with nine collaborator modules: `core` (for orchestrators and state machines), `repositories` (for persistence), `models` (for domain entities), `helpers`, `agent_matching`, `executor` (for HTTP communication with the Execution Service), `auth`, `prompts`, and `utils`. This wide fan-out to nine collaborators reflects the module's role as the primary composition point for business logic, though the zero fan-in suggests upstream routing logic resides elsewhere (likely in handlers or API controllers).

The service layer's zero fan-in and zero fan-out metrics indicate it sits at an intermediate layer: it depends on foundational modules but is not itself depended upon by any sibling modules within the `services` directory, implying that higher-level entry points (API routes, CLI commands) import directly from individual service classes rather than from a shared services abstraction. Files like `conversation_builder_service.py` (a no-op maintained for backward compatibility) and `context_builder_service.py` (RAG retrieval from Enterprise Memory) illustrate the module's evolutionary trajectory—some services remain as placeholders while others implement sophisticated multi-stage LLM workflows with Redis-backed caching and semantic similarity checks. For a complete file listing and detailed per-file purposes, see the Codebase Guide entry for `services`.

_Domain hint: `Enterprise AI workflow automation and orchestration (agentic journey building with RAG, planning, and execution)`_

## Responsibility

This module is the service layer of the reinvention AI integration hub, orchestrating business logic for AI-driven workflow journey building, planning, and execution. It provides services for agent registry management with caching, RAG-based document retrieval and context building from Enterprise Memory, LLM-based conversation intent detection, summarization, and subskill classification, workflow plan parsing with agent matching, journey lifecycle orchestration via state machines, HTTP communication with the Execution Service, evaluation of journey faithfulness via LLM-as-judge, Redis-backed exact and semantic LLM response caching, transformation of marketplace manifests into internal agent registry entries, and extraction of structured form metadata from LLM outputs. The `JourneyBuilderService` acts as the central orchestrator, composing the other services with core (orchestrators, state machines, MCP connectors), repositories, models, and helpers to drive end-to-end workflow creation and streaming execution.

## At a glance

| Dimension | Value |
|---|---|
| Files | 18 |
| Public surface | 29 symbol(s) |
| Collaborators | 9 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `AgentRegistryService`
- `get_agent_registry_service`
- `ContextBuilderService`
- `get_context_builder_service`
- `detect_journey_phase`
- `ConversationBuilderService`
- `ConversationIntentDetector`
- `UnifiedIntentResult`
- `UnifiedRoutingResult`
- `ExecutionIntentResult`
- `ConversationSummarizer`
- `DocumentProcessor`
- `detect_skill_for_request`
- `DocumentRetrievalService`
- `DocumentContent`
- `get_document_retrieval_service`
- `EvaluationService`
- `ExecutionServiceClient`
- `get_execution_service_client`
- `FormMetadataExtractor`
- `JourneyBuilderService`
- `transform_marketplace_manifest`
- `PlanningService`
- `WorkflowNotFoundError`
- `RedisLlmCacheService`
- `get_llm_cache_service`
- `SubskillClassifier`
- `WorkflowMatchingService`
- `WorkflowPlanParser`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/services/__init__.py` | This file serves as the package initializer for the services module, exposing the main service cl… | `agent_registry_service`, `document_retrieval_service` |
| `src/reinvention_ai_integration_hub/services/agent_registry_service.py` | This file provides a service layer for managing agent registry operations with in-memory caching… | `AgentRegistryService`, `get_agent_registry_service` |
| `src/reinvention_ai_integration_hub/services/context_builder_service.py` | This file implements the ContextBuilderService, which retrieves and formats journey context from… | `load_context_builder_config`, `detect_journey_phase`, `ContextBuilderService`, … (+1) |
| `src/reinvention_ai_integration_hub/services/conversation_builder_service.py` | Provides a no-op conversation builder service maintained for backward compatibility. All ITSM tic… | `ConversationBuilderService`, `get_conversation_builder_service` |
| `src/reinvention_ai_integration_hub/services/conversation_intent_detector.py` | Provides conversation intent detection for routing and classifying user messages in workflow conv… | `ExecutionIntentResult`, `UnifiedIntentResult`, `UnifiedRoutingResult`, … (+1) |
| `src/reinvention_ai_integration_hub/services/conversation_summarizer.py` | This file provides conversation summarization functionality that extracts critical information fr… | `ConversationSummarizer`, `get_conversation_summarizer` |
| `src/reinvention_ai_integration_hub/services/document_processor.py` | Orchestrates document retrieval, skill detection, and context injection for chat requests in an e… | `DocumentProcessor`, `get_skill_registry`, `get_pinned_agent_map`, … (+6) |
| `src/reinvention_ai_integration_hub/services/document_retrieval_service.py` | Provides document retrieval capabilities from an Enterprise Memory API using RAG (Retrieval-Augme… | `DocumentContent`, `DocumentRetrievalService`, `get_document_retrieval_service` |
| `src/reinvention_ai_integration_hub/services/evaluation_service.py` | This file implements an evaluation service that uses LLM-as-judge methodology to assess journey f… | `EvaluationService` |
| `src/reinvention_ai_integration_hub/services/execution_service_client.py` | Provides an HTTP client for communicating with the Execution Service, managing journey lifecycle… | `ExecutionServiceClient`, `get_execution_service_client`, `close_execution_service_client` |
| `src/reinvention_ai_integration_hub/services/form_metadata_extractor.py` | This file provides a service for extracting structured metadata (forms, hidden fields, workflow I… | `FormMetadataExtractor` |
| `src/reinvention_ai_integration_hub/services/journey_builder_service.py` | The JourneyBuilderService orchestrates AI-driven workflow journey creation and execution, integra… | `JourneyBuilderService` |
| `src/reinvention_ai_integration_hub/services/manifest_transformer.py` | This file is responsible for transforming SynOps marketplace manifests into internal AgentRegistr… | `transform_marketplace_manifest` |
| `src/reinvention_ai_integration_hub/services/planning_service.py` | This file implements PlanningService, which manages the full workflow lifecycle using a state mac… | `WorkflowNotFoundError`, `PlanningService` |
| `src/reinvention_ai_integration_hub/services/redis_llm_cache_service.py` | This file implements a Redis-based caching service for LLM chat completions, providing both exact… | `RedisLlmCacheService`, `LiteLLMTextVectorizer`, `LiteLLMSemanticReranker`, … (+1) |
| `src/reinvention_ai_integration_hub/services/subskill_classifier.py` | This file provides subskill classification for user prompts by matching trigger keywords or using… | `SubskillClassifier`, `_resolve_env_refs`, `_extract_json_object` |
| `src/reinvention_ai_integration_hub/services/workflow_matching_service.py` | This file provides a service layer for matching workflow steps to appropriate agents, supporting… | `WorkflowMatchingService` |
| `src/reinvention_ai_integration_hub/services/workflow_plan_parser.py` | This file is responsible for parsing workflow plans from LLM-generated content, validating them,… | `WorkflowPlanParser`, `_derive_subphase_from_phase`, `_resolve_subphase_name`, … (+2) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__services.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
