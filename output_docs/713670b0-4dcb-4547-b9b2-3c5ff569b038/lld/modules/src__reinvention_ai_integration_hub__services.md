# Module — `src/reinvention_ai_integration_hub/services` (LLD)

The `src/reinvention_ai_integration_hub/services` module presents an empty public surface despite housing 18 implementation files, signaling that these services are either consumed through internal re-export pathways or remain orphaned from the dependency graph. Zero fan-in and zero fan-out confirm isolation: no other module explicitly imports from this directory, and no collaborators appear in the substrate. This is a layering smell—services typically sit mid-stack with upward dependencies on models and downward dependents in routers or handlers, yet none materialize here. The files themselves carry well-defined responsibilities: `agent_registry_service.py` manages in-memory agent caching, `context_builder_service.py` retrieves journey context from Enterprise Search, and `conversation_intent_detector.py` applies LLM-based classification for routing. The absence of exported symbols in the `__init__.py` or visible coupling suggests that instantiation and wiring occur elsewhere, possibly in a composition root outside this subtree or via dynamic import patterns that static analysis cannot trace.

A reviewer onboarding to this module should treat it as a loosely coupled service inventory rather than a cohesive layer with enforced boundaries. The lack of fan-in raises the question of whether these services are dead code, invoked only by tests, or imported through parent package re-exports that obscure the true dependency graph. For the file-level inventory and individual service purposes, consult the **Codebase Guide** entry for `src/reinvention_ai_integration_hub/services`, which enumerates all 18 files and their documented roles.

## Responsibility

(no responsibility returned)

## At a glance

| Dimension | Value |
|---|---|
| Files | 18 |
| Public surface | 0 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/services/__init__.py` | This is the services package initialization file that consolidates and exports the core service m… | `agent_registry_service`, `document_retrieval_service` |
| `src/reinvention_ai_integration_hub/services/agent_registry_service.py` | Provides a service layer for managing agent registry operations with in-memory caching, cache inv… | `AgentRegistryService`, `get_agent_registry_service` |
| `src/reinvention_ai_integration_hub/services/context_builder_service.py` | This file provides the ContextBuilderService, which retrieves journey context from Enterprise Mem… | `ContextBuilderService`, `load_context_builder_config`, `detect_journey_phase`, … (+1) |
| `src/reinvention_ai_integration_hub/services/conversation_builder_service.py` | Provides a no-op placeholder service for conversation building functionality, maintained for back… | `ConversationBuilderService`, `get_conversation_builder_service` |
| `src/reinvention_ai_integration_hub/services/conversation_intent_detector.py` | This file provides intent detection services for conversation routing, using LLM-based classifica… | `ExecutionIntentResult`, `UnifiedIntentResult`, `UnifiedRoutingResult`, … (+1) |
| `src/reinvention_ai_integration_hub/services/conversation_summarizer.py` | This file provides a service for generating concise conversation summaries from chat messages. It… | `ConversationSummarizer`, `get_conversation_summarizer` |
| `src/reinvention_ai_integration_hub/services/document_processor.py` | This file implements the DocumentProcessor service, which orchestrates document retrieval, contex… | `DocumentProcessor` |
| `src/reinvention_ai_integration_hub/services/document_retrieval_service.py` | This file provides a service for retrieving documents from an Enterprise Memory API using RAG (re… | `DocumentContent`, `DocumentRetrievalService`, `get_document_retrieval_service` |
| `src/reinvention_ai_integration_hub/services/evaluation_service.py` | This file implements an LLM-as-judge evaluation service that assesses AI journey outputs by compa… | `EvaluationService` |
| `src/reinvention_ai_integration_hub/services/execution_service_client.py` | Provides an HTTP client for communicating with the Execution Service from JourneyBuilder (JB), ha… | `ExecutionServiceClient`, `get_execution_service_client`, `close_execution_service_client` |
| `src/reinvention_ai_integration_hub/services/form_metadata_extractor.py` | This file provides the FormMetadataExtractor service which extracts structured metadata (forms, p… | `FormMetadataExtractor` |
| `src/reinvention_ai_integration_hub/services/journey_builder_service.py` | This file implements the JourneyBuilderService, the primary orchestrator for AI-powered workflow… | `JourneyBuilderService`, `_execution_conversation_summary_text`, `_build_execution_conversation_summary`, … (+5) |
| `src/reinvention_ai_integration_hub/services/manifest_transformer.py` | This file transforms SynOps marketplace manifests into internal AgentRegistryCreate format, handl… | `transform_marketplace_manifest`, `_SSRFSafeTransport` |
| `src/reinvention_ai_integration_hub/services/planning_service.py` | This file provides the PlanningService, which manages the complete lifecycle of AI planning workf… | `WorkflowNotFoundError`, `PlanningService` |
| `src/reinvention_ai_integration_hub/services/redis_llm_cache_service.py` | This file provides a Redis-based caching service for LLM requests and responses with semantic sea… | `RedisLlmCacheService`, `LiteLLMTextVectorizer`, `LiteLLMSemanticReranker`, … (+1) |
| `src/reinvention_ai_integration_hub/services/subskill_classifier.py` | Provides a classifier service that analyzes user prompts to select appropriate subskills from a c… | `SubskillClassifier`, `_resolve_env_refs`, `_extract_json_object` |
| `src/reinvention_ai_integration_hub/services/workflow_matching_service.py` | Provides workflow-to-agent matching services using single-shot LLM or hybrid matching strategies,… | `WorkflowMatchingService` |
| `src/reinvention_ai_integration_hub/services/workflow_plan_parser.py` | This file is responsible for parsing, validating, and enriching workflow plans produced by LLMs.… | `WorkflowPlanParser`, `_derive_subphase_from_phase`, `_resolve_subphase_name`, … (+2) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__services.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
