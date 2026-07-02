# Module — `src/reinvention_ai_integration_hub/services` (LLD)

The `src/reinvention_ai_integration_hub/services` module sits in isolation with zero fan-in and zero fan-out, indicating that none of its 18 files export a public surface consumed by sibling modules. The substrate confirms an empty `public_surface` array and lists no `dependent_modules` or `dependency_modules`, a pattern consistent with either internal-only orchestration or a module awaiting integration. Sample files suggest genuine service-layer concerns—`agent_registry_service.py`, `context_builder_service.py`, `conversation_intent_detector.py`, and `conversation_summarizer.py`—yet the absence of downstream consumers means these capabilities remain encapsulated or called exclusively through reflection, dynamic dispatch, or external entry points not visible to static analysis.

This zero-coupling footprint raises a navigability question for readers: if `services` exports nothing, where do callers obtain references to `AgentRegistryService` or `ContextBuilderService`? The `__init__.py` aggregates exports, but without dependent modules the aggregation serves no intra-codebase client. A stub implementation in `conversation_builder_service.py` further hints at incomplete wiring. For onboarding engineers, this module represents a pool of service logic that must be manually threaded into request handlers or composition roots elsewhere in the codebase—no automatic discoverability through import graphs.

Consult the **Codebase Guide** entry for `src/reinvention_ai_integration_hub/services` to see the full file manifest and per-file purposes that clarify which services are production-ready versus stubs.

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
| `src/reinvention_ai_integration_hub/services/__init__.py` | This is a services package initialization file that aggregates and exports service modules for th… | `agent_registry_service`, `document_retrieval_service` |
| `src/reinvention_ai_integration_hub/services/agent_registry_service.py` | This file implements AgentRegistryService, a service layer for managing agent registry operations… | `AgentRegistryService`, `get_agent_registry_service` |
| `src/reinvention_ai_integration_hub/services/context_builder_service.py` | This file implements the ContextBuilderService, which retrieves and synthesizes journey context f… | `ContextBuilderService`, `get_context_builder_service`, `load_context_builder_config`, … (+1) |
| `src/reinvention_ai_integration_hub/services/conversation_builder_service.py` | This file provides a no-op stub implementation of ConversationBuilderService that delegates all I… | `ConversationBuilderService`, `get_conversation_builder_service` |
| `src/reinvention_ai_integration_hub/services/conversation_intent_detector.py` | This file provides LLM-based intent detection and classification for conversation flows, includin… | `ExecutionIntentResult`, `UnifiedIntentResult`, `UnifiedRoutingResult`, … (+1) |
| `src/reinvention_ai_integration_hub/services/conversation_summarizer.py` | This file provides a conversation summarization service that extracts key information from chat t… | `ConversationSummarizer`, `get_conversation_summarizer` |
| `src/reinvention_ai_integration_hub/services/document_processor.py` | This file provides the DocumentProcessor service, which orchestrates document retrieval, skill de… | `DocumentProcessor` |
| `src/reinvention_ai_integration_hub/services/document_retrieval_service.py` | Provides document retrieval functionality from Enterprise Memory API using RAG (Retrieval-Augment… | `DocumentContent`, `DocumentRetrievalService`, `get_document_retrieval_service` |
| `src/reinvention_ai_integration_hub/services/evaluation_service.py` | Provides an LLM-as-judge evaluation service that assesses AI-generated journey outputs for faithf… | `EvaluationService` |
| `src/reinvention_ai_integration_hub/services/execution_service_client.py` | Provides an HTTP client for communicating with the Execution Service API, managing journey lifecy… | `ExecutionServiceClient`, `get_execution_service_client`, `close_execution_service_client` |
| `src/reinvention_ai_integration_hub/services/form_metadata_extractor.py` | Provides utilities to extract structured metadata (forms, titles, workflows, goals) from LLM resp… | `FormMetadataExtractor` |
| `src/reinvention_ai_integration_hub/services/journey_builder_service.py` | This file is the main facade service for journey building. It coordinates tenant configuration, M… | `JourneyBuilderService`, `_execution_conversation_summary_text`, `_build_execution_conversation_summary`, … (+5) |
| `src/reinvention_ai_integration_hub/services/manifest_transformer.py` | This file transforms SynOps marketplace manifest JSON documents into standardized AgentRegistryCr… | `transform_marketplace_manifest`, `_validate_marketplace_manifest`, `_fetch_agent_card`, … (+4) |
| `src/reinvention_ai_integration_hub/services/planning_service.py` | This file provides a service layer for managing workflow lifecycle and state transitions in a pla… | `WorkflowNotFoundError`, `PlanningService` |
| `src/reinvention_ai_integration_hub/services/redis_llm_cache_service.py` | Provides Redis-backed caching for LLM requests and responses with both exact-match and semantic s… | `RedisLlmCacheService`, `LiteLLMTextVectorizer`, `LiteLLMSemanticReranker`, … (+1) |
| `src/reinvention_ai_integration_hub/services/subskill_classifier.py` | Provides a classifier service that analyzes user prompts to determine which subskill (specialized… | `SubskillClassifier` |
| `src/reinvention_ai_integration_hub/services/workflow_matching_service.py` | This file implements a service that matches workflow steps to appropriate agents using different… | `WorkflowMatchingService` |
| `src/reinvention_ai_integration_hub/services/workflow_plan_parser.py` | Parses, validates, and enriches LLM-generated workflow plans by extracting steps from JSON/markdo… | `WorkflowPlanParser`, `_derive_subphase_from_phase`, `_resolve_subphase_name`, … (+2) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__services.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
