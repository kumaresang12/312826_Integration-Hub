# Module — `src/reinvention_ai_integration_hub/services` (LLD)

The `src/reinvention_ai_integration_hub/services` module anchors the service layer for this AI-powered journey orchestration platform, with 18 files exposing 23 public symbols and collaborating with 9 other modules across `core`, `repositories`, `models`, `agent_matching`, `helpers`, `auth`, `prompts`, `utils`, and `executor`. Zero fan-in and zero fan-out on the module graph indicate that this directory is not tracked as a dependency node in the higher-level component topology—likely a consequence of the system treating `services` as a collection of sibling capabilities rather than a single cohesive unit. `JourneyBuilderService` stands out as the composition root, orchestrating agent registry (`AgentRegistryService`), RAG-based document retrieval (`DocumentRetrievalService`, `ContextBuilderService`, `DocumentProcessor`), conversation intent detection and summarization (`ConversationIntentDetector`, `ConversationSummarizer`), workflow planning (`PlanningService`, `WorkflowMatchingService`, `WorkflowPlanParser`), and execution dispatch via `ExecutionServiceClient`.

The public surface includes factory functions like `get_agent_registry_service`, `get_context_builder_service`, and `get_document_retrieval_service`, which suggest a lightweight service locator pattern for wiring dependencies at runtime. `ConversationBuilderService` is flagged in its file metadata as a no-op backward-compatibility shim, signaling an incomplete migration where older ITSM ticket workflows still reference this interface. The breadth of collaborators—spanning repositories, agent matching logic, prompt engineering, and execution control—indicates that this module sits at the orchestration tier, fanning out to domain logic and infrastructure without becoming a dependency itself. For file-level detail and the full 18-file roster, consult the Codebase Guide entry for `src/reinvention_ai_integration_hub/services`.

_Domain hint: `AI-powered enterprise workflow/journey orchestration and agent integration platform`_

## Responsibility

This module implements the service layer of the Reinvention AI Integration Hub, orchestrating business logic for AI-powered journey building, workflow planning, and conversational agent flows. It provides services for agent registry management with in-memory caching (`AgentRegistryService`), document retrieval and RAG-based context injection (`DocumentRetrievalService`, `ContextBuilderService`, `DocumentProcessor`), conversation handling (`ConversationIntentDetector`, `ConversationSummarizer`, `ConversationBuilderService`, `FormMetadataExtractor`), workflow planning and execution (`PlanningService`, `WorkflowMatchingService`, `WorkflowPlanParser`, `JourneyBuilderService`, `ExecutionServiceClient`), LLM response evaluation (`EvaluationService`), Redis-backed LLM caching (`RedisLlmCacheService`), skill classification (`SubskillClassifier`), and marketplace manifest transformation (`transform_marketplace_manifest`). The `JourneyBuilderService` acts as the central orchestrator composing most of the other services in this package with core orchestration, repositories, and helpers modules.

## At a glance

| Dimension | Value |
|---|---|
| Files | 18 |
| Public surface | 23 symbol(s) |
| Collaborators | 9 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `AgentRegistryService`
- `get_agent_registry_service`
- `ContextBuilderService`
- `get_context_builder_service`
- `ConversationBuilderService`
- `ConversationIntentDetector`
- `ConversationSummarizer`
- `DocumentProcessor`
- `DocumentRetrievalService`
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
| `src/reinvention_ai_integration_hub/services/__init__.py` | This file serves as the services package initializer, exposing the main service modules for agent… | `agent_registry_service`, `document_retrieval_service` |
| `src/reinvention_ai_integration_hub/services/agent_registry_service.py` | This file provides a service layer for managing agent registry operations with in-memory caching,… | `AgentRegistryService`, `get_agent_registry_service` |
| `src/reinvention_ai_integration_hub/services/context_builder_service.py` | This file provides the ContextBuilderService, which retrieves and formats journey context from En… | `ContextBuilderService`, `load_context_builder_config`, `detect_journey_phase`, … (+1) |
| `src/reinvention_ai_integration_hub/services/conversation_builder_service.py` | Provides a no-op conversation builder service for backward compatibility. All ITSM ticket convers… | `ConversationBuilderService`, `get_conversation_builder_service` |
| `src/reinvention_ai_integration_hub/services/conversation_intent_detector.py` | This file provides intent detection and classification services for conversational AI workflows.… | `ExecutionIntentResult`, `UnifiedIntentResult`, `UnifiedRoutingResult`, … (+1) |
| `src/reinvention_ai_integration_hub/services/conversation_summarizer.py` | This file provides a service for generating conversation summaries by extracting key facts, URLs,… | `ConversationSummarizer`, `get_conversation_summarizer` |
| `src/reinvention_ai_integration_hub/services/document_processor.py` | This file implements a service responsible for processing documents and context injection in chat… | `DocumentProcessor` |
| `src/reinvention_ai_integration_hub/services/document_retrieval_service.py` | This file implements a document retrieval service that integrates Enterprise Memory API with Lite… | `DocumentContent`, `DocumentRetrievalService`, `get_document_retrieval_service` |
| `src/reinvention_ai_integration_hub/services/evaluation_service.py` | Provides LLM-as-judge evaluation capabilities for assessing journey generation quality by compari… | `EvaluationService` |
| `src/reinvention_ai_integration_hub/services/execution_service_client.py` | Provides an HTTP client for communicating with the Journey Execution Service. It manages journey… | `ExecutionServiceClient`, `get_execution_service_client`, `close_execution_service_client` |
| `src/reinvention_ai_integration_hub/services/form_metadata_extractor.py` | This file extracts structured metadata from LLM responses and conversation history, parsing vario… | `FormMetadataExtractor` |
| `src/reinvention_ai_integration_hub/services/journey_builder_service.py` | This file implements the main JourneyBuilderService, which orchestrates AI-powered journey buildi… | `JourneyBuilderService`, `_execution_conversation_summary_text`, `_build_execution_conversation_summary`, … (+5) |
| `src/reinvention_ai_integration_hub/services/manifest_transformer.py` | This file transforms SynOps marketplace manifests into internal agent registry records by validat… | `transform_marketplace_manifest` |
| `src/reinvention_ai_integration_hub/services/planning_service.py` | This file provides a service layer for managing workflow lifecycle operations including creation,… | `WorkflowNotFoundError`, `PlanningService` |
| `src/reinvention_ai_integration_hub/services/redis_llm_cache_service.py` | This file provides a Redis-backed LLM cache service with exact-match and semantic similarity cach… | `RedisLlmCacheService`, `LiteLLMTextVectorizer`, `LiteLLMSemanticReranker`, … (+1) |
| `src/reinvention_ai_integration_hub/services/subskill_classifier.py` | This file implements a service for classifying user prompts to determine which subskill should be… | `SubskillClassifier`, `_resolve_env_refs`, `_extract_json_object` |
| `src/reinvention_ai_integration_hub/services/workflow_matching_service.py` | This file provides a service for matching workflow steps to appropriate AI agents using either si… | `WorkflowMatchingService` |
| `src/reinvention_ai_integration_hub/services/workflow_plan_parser.py` | This file is responsible for parsing, validating, and enriching workflow plans from LLM-generated… | `WorkflowPlanParser`, `_derive_subphase_from_phase`, `_resolve_subphase_name`, … (+2) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__services.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
