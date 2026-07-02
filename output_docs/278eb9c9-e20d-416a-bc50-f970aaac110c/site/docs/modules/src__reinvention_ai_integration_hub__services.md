# Module — `src/reinvention_ai_integration_hub/services`

## Responsibility

(no responsibility returned)

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/services/__init__.py` | This file serves as the services module initialization for the reinvention_ai_integration_hub pac… | `agent_registry_service`, `document_retrieval_service` |
| `src/reinvention_ai_integration_hub/services/agent_registry_service.py` | Provides a service layer for managing agent registry operations with in-memory caching, cache inv… | `AgentRegistryService`, `get_agent_registry_service` |
| `src/reinvention_ai_integration_hub/services/context_builder_service.py` | This file provides the ContextBuilderService, which retrieves, synthesizes, and formats journey c… | `ContextBuilderService`, `get_context_builder_service`, `load_context_builder_config`, … (+1) |
| `src/reinvention_ai_integration_hub/services/conversation_builder_service.py` | Provides a no-op conversation builder service that intentionally does nothing on the server side,… | `ConversationBuilderService`, `get_conversation_builder_service` |
| `src/reinvention_ai_integration_hub/services/conversation_intent_detector.py` | This file provides conversation intent classification services using LLM-based analysis to detect… | `ExecutionIntentResult`, `UnifiedIntentResult`, `UnifiedRoutingResult`, … (+1) |
| `src/reinvention_ai_integration_hub/services/conversation_summarizer.py` | This file provides conversation summarization functionality by extracting critical information (U… | `ConversationSummarizer`, `get_conversation_summarizer` |
| `src/reinvention_ai_integration_hub/services/document_processor.py` | This file is responsible for orchestrating document retrieval (RAG), skill-based prompt routing,… | `DocumentProcessor` |
| `src/reinvention_ai_integration_hub/services/document_retrieval_service.py` | This file implements the DocumentRetrievalService, which integrates with Enterprise Memory API to… | `DocumentContent`, `DocumentRetrievalService`, `get_document_retrieval_service` |
| `src/reinvention_ai_integration_hub/services/evaluation_service.py` | Provides an LLM-as-judge evaluation service that assesses AI journey performance by scoring faith… | `EvaluationService` |
| `src/reinvention_ai_integration_hub/services/execution_service_client.py` | Provides an HTTP client for communicating with the Execution Service, managing journey lifecycle… | `ExecutionServiceClient`, `get_execution_service_client`, `close_execution_service_client` |
| `src/reinvention_ai_integration_hub/services/form_metadata_extractor.py` | This file is responsible for extracting and parsing structured metadata (forms, workflow IDs, pro… | `FormMetadataExtractor` |
| `src/reinvention_ai_integration_hub/services/journey_builder_service.py` | This file implements JourneyBuilderService, the core orchestrator for AI-powered journey building… | `JourneyBuilderService` |
| `src/reinvention_ai_integration_hub/services/manifest_transformer.py` | This file transforms marketplace manifests (SynOps/Agent templates) into normalized AgentRegistry… | `transform_marketplace_manifest` |
| `src/reinvention_ai_integration_hub/services/planning_service.py` | This file implements a service layer for managing AI workflow planning lifecycles. It provides me… | `WorkflowNotFoundError`, `PlanningService` |
| `src/reinvention_ai_integration_hub/services/redis_llm_cache_service.py` | This file implements a Redis-based caching service for LLM requests and responses, providing both… | `RedisLlmCacheService`, `LiteLLMTextVectorizer`, `LiteLLMSemanticReranker`, … (+1) |
| `src/reinvention_ai_integration_hub/services/subskill_classifier.py` | Implements a subskill classifier service that routes user prompts to appropriate subskills using… | `SubskillClassifier`, `_resolve_env_refs`, `_extract_json_object` |
| `src/reinvention_ai_integration_hub/services/workflow_matching_service.py` | This file provides a service for matching workflow steps to AI agents using either single-shot LL… | `WorkflowMatchingService` |
| `src/reinvention_ai_integration_hub/services/workflow_plan_parser.py` | This file is responsible for parsing and validating workflow plans from LLM-generated content, ex… | `WorkflowPlanParser`, `_derive_subphase_from_phase`, `_resolve_subphase_name`, … (+2) |

---

See also: [Modules index](index.md) — every module in this run.
