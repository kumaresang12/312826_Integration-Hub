# Module — `src/reinvention_ai_integration_hub/services` (LLD)

The `src/reinvention_ai_integration_hub/services` module stands isolated with zero fan-in and zero fan-out, containing 18 files but exposing no public surface through its `__init__.py`. This configuration indicates either an internal staging area where services are consumed via direct file imports rather than package-level exports, or a design where each service file is independently imported by higher-level orchestrators. The absence of collaborators and dependent modules suggests this module operates as a collection of loosely coupled service implementations—files like `agent_registry_service.py`, `context_builder_service.py`, and `conversation_intent_detector.py` likely encapsulate domain logic but are not yet wired into a cohesive service layer contract.

Without exported symbols, consumers must reach into individual `.py` files, bypassing the package boundary and creating implicit coupling that won't surface in this dependency graph. The presence of `conversation_builder_service.py` as a deprecated no-op hints at API evolution in progress, while `conversation_summarizer.py` and `conversation_intent_detector.py` suggest LLM-driven capabilities central to the hub's conversational workflows. The zero-collaborator count is a red flag for either incomplete instrumentation or a module not yet integrated into the broader architecture—neither its responsibilities nor its consumers are discoverable from this vantage point.

For the complete file manifest and per-file purposes within `src/reinvention_ai_integration_hub/services`, consult the Codebase Guide entry for this module.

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
| `src/reinvention_ai_integration_hub/services/__init__.py` | This file serves as the services package initializer, aggregating and re-exporting service module… | `agent_registry_service`, `document_retrieval_service` |
| `src/reinvention_ai_integration_hub/services/agent_registry_service.py` | This file provides a service layer for managing agent registry operations with intelligent in-mem… | `AgentRegistryService`, `get_agent_registry_service` |
| `src/reinvention_ai_integration_hub/services/context_builder_service.py` | This file implements a service that retrieves and formats journey context from Enterprise Memory… | `ContextBuilderService`, `get_context_builder_service`, `load_context_builder_config`, … (+1) |
| `src/reinvention_ai_integration_hub/services/conversation_builder_service.py` | Provides a deprecated no-op conversation builder service for backward compatibility. All ITSM tic… | `ConversationBuilderService`, `get_conversation_builder_service` |
| `src/reinvention_ai_integration_hub/services/conversation_intent_detector.py` | Provides LLM-based intent detection and classification for conversational AI workflows, including… | `ExecutionIntentResult`, `UnifiedIntentResult`, `UnifiedRoutingResult`, … (+1) |
| `src/reinvention_ai_integration_hub/services/conversation_summarizer.py` | Provides a service to generate conversation summaries by combining regex-based extraction of URLs… | `ConversationSummarizer`, `get_conversation_summarizer` |
| `src/reinvention_ai_integration_hub/services/document_processor.py` | This file provides the DocumentProcessor service, which orchestrates document retrieval, skill de… | `DocumentProcessor` |
| `src/reinvention_ai_integration_hub/services/document_retrieval_service.py` | This file implements a document retrieval service that integrates with Enterprise Memory API for… | `DocumentContent`, `DocumentRetrievalService`, `get_document_retrieval_service` |
| `src/reinvention_ai_integration_hub/services/evaluation_service.py` | This file implements an LLM-as-judge evaluation service that assesses journey faithfulness and ac… | `EvaluationService` |
| `src/reinvention_ai_integration_hub/services/execution_service_client.py` | This file provides an HTTP client for interacting with the Execution Service REST API, managing j… | `ExecutionServiceClient`, `get_execution_service_client`, `close_execution_service_client` |
| `src/reinvention_ai_integration_hub/services/form_metadata_extractor.py` | This file provides the FormMetadataExtractor service class that parses and extracts structured me… | `FormMetadataExtractor` |
| `src/reinvention_ai_integration_hub/services/journey_builder_service.py` | This file implements the JourneyBuilderService, which orchestrates AI-powered workflow planning a… | `JourneyBuilderService`, `_execution_conversation_summary_text`, `_build_execution_conversation_summary`, … (+5) |
| `src/reinvention_ai_integration_hub/services/manifest_transformer.py` | This file is responsible for transforming SynOps marketplace agent manifests into internal AgentR… | `transform_marketplace_manifest` |
| `src/reinvention_ai_integration_hub/services/planning_service.py` | This file provides a service layer for managing workflow lifecycle and state transitions in a pla… | `WorkflowNotFoundError`, `PlanningService` |
| `src/reinvention_ai_integration_hub/services/redis_llm_cache_service.py` | Provides a Redis-backed caching service for LLM (Large Language Model) chat completions with both… | `RedisLlmCacheService`, `get_llm_cache_service`, `LiteLLMTextVectorizer`, … (+1) |
| `src/reinvention_ai_integration_hub/services/subskill_classifier.py` | This file provides SubskillClassifier, a service that analyzes user prompts to determine which su… | `SubskillClassifier`, `_resolve_env_refs`, `_extract_json_object` |
| `src/reinvention_ai_integration_hub/services/workflow_matching_service.py` | This file provides a service layer for matching workflow steps to appropriate AI agents using eit… | `WorkflowMatchingService` |
| `src/reinvention_ai_integration_hub/services/workflow_plan_parser.py` | This file is responsible for parsing LLM-generated workflow plans from raw text or JSON content i… | `WorkflowPlanParser`, `_derive_subphase_from_phase`, `_resolve_subphase_name`, … (+2) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__services.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
