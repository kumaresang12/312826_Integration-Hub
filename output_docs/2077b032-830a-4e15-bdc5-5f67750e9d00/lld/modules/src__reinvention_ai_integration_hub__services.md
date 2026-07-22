# Module — `src/reinvention_ai_integration_hub/services` (LLD)

The `src/reinvention_ai_integration_hub/services` module holds 19 files implementing business-logic services for agent orchestration, conversation analysis, and context retrieval, yet it exposes no public surface and participates in zero fan-in or fan-out relationships. This absence of exported symbols suggests the module may be serving as a private implementation detail consumed exclusively through reflection, dynamic imports, or side-channel registration—patterns that obscure static dependency analysis and make reasoning about layer boundaries difficult. Without a declared public surface, reviewers cannot determine which services constitute stable contracts versus internal implementation details subject to change.

The sample files reveal a mix of active service concerns—`agent_registry_service.py` for agent lifecycle management, `context_builder_service.py` for journey context assembly, `conversation_intent_detector.py` for LLM-driven classification—and deprecated stubs like `conversation_builder_service.py` retained for backward compatibility. The package initializer at `__init__.py` aggregates and re-exports these services, which likely explains the centralized consumption pattern, though the substrate shows no collaborators importing from this namespace. This configuration implies either that consumers import directly from submodules (bypassing the public surface convention) or that the module's integration occurs through non-static mechanisms not visible to dependency tooling.

For the file-level breakdown of this module's 19 components and their individual purposes, consult the Codebase Guide entry for `src/reinvention_ai_integration_hub/services`.

## Responsibility

(no responsibility returned)

## At a glance

| Dimension | Value |
|---|---|
| Files | 19 |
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
| `src/reinvention_ai_integration_hub/services/conversation_intent_detector.py` | This file provides LLM-based intent classification for conversational AI workflows, detecting use… | `ExecutionIntentResult`, `UnifiedIntentResult`, `UnifiedRoutingResult`, … (+1) |
| `src/reinvention_ai_integration_hub/services/conversation_summarizer.py` | Provides a service to generate conversation summaries by combining regex-based extraction of URLs… | `ConversationSummarizer`, `get_conversation_summarizer` |
| `src/reinvention_ai_integration_hub/services/document_processor.py` | This file provides the DocumentProcessor service, which orchestrates document retrieval, skill de… | `DocumentProcessor` |
| `src/reinvention_ai_integration_hub/services/document_retrieval_service.py` | This file implements a document retrieval service that integrates with Enterprise Memory API for… | `DocumentContent`, `DocumentRetrievalService`, `get_document_retrieval_service` |
| `src/reinvention_ai_integration_hub/services/evaluation_service.py` | This file implements an LLM-as-judge evaluation service that assesses journey faithfulness and ac… | `EvaluationService` |
| `src/reinvention_ai_integration_hub/services/execution_service_client.py` | This file provides an HTTP client for interacting with the Execution Service REST API, managing j… | `ExecutionServiceClient`, `get_execution_service_client`, `close_execution_service_client` |
| `src/reinvention_ai_integration_hub/services/form_metadata_extractor.py` | This file provides the FormMetadataExtractor service class responsible for parsing and extracting… | `FormMetadataExtractor` |
| `src/reinvention_ai_integration_hub/services/journey_builder_service.py` | This file implements the core JourneyBuilderService, which orchestrates AI-powered workflow plann… | `JourneyBuilderService`, `_execution_conversation_summary_text`, `_build_execution_conversation_summary`, … (+5) |
| `src/reinvention_ai_integration_hub/services/manifest_transformer.py` | This file transforms marketplace agent manifests into standardized AgentRegistryCreate objects by… | `transform_marketplace_manifest` |
| `src/reinvention_ai_integration_hub/services/planning_service.py` | This file provides a service layer for managing workflow lifecycle and state transitions in a pla… | `WorkflowNotFoundError`, `PlanningService` |
| `src/reinvention_ai_integration_hub/services/redis_llm_cache_service.py` | Provides a Redis-backed caching service for LLM (Large Language Model) chat completions with both… | `RedisLlmCacheService`, `get_llm_cache_service`, `LiteLLMTextVectorizer`, … (+1) |
| `src/reinvention_ai_integration_hub/services/resource_enrichment_service.py` | Provides resource enrichment functionality for LLM responses, specifically handling YouTube URL v… | `_is_watchable_youtube_url`, `parse_resource_intent`, `strip_resource_intent`, … (+6) |
| `src/reinvention_ai_integration_hub/services/subskill_classifier.py` | This file provides SubskillClassifier, a service that analyzes user prompts to determine which su… | `SubskillClassifier`, `_resolve_env_refs`, `_extract_json_object` |
| `src/reinvention_ai_integration_hub/services/workflow_matching_service.py` | Provides workflow-to-agent matching by coordinating single-shot LLM and hybrid (LLM + A2A) matchi… | `WorkflowMatchingService` |
| `src/reinvention_ai_integration_hub/services/workflow_plan_parser.py` | This file is responsible for parsing, validating, and enriching LLM-generated workflow plans by e… | `WorkflowPlanParser`, `_derive_subphase_from_phase`, `_resolve_subphase_name`, … (+2) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__services.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
