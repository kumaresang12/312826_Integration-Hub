# Feature flags — code-analyser-repo-qvjuh6q1

**4 unique flag(s)** across 1 provider(s). Each row collapses every call site that reads the flag; the citation column shows the first few sites and a `+N more` indicator when the flag is referenced more widely.

## env_var — 4 flag(s)

| Key | Default | Detector | Call sites |
|---|---|---|---|
| `ENABLE_DYNAMIC_SUBSKILLS` | `"true"` | env_flag_getenv | `src/reinvention_ai_integration_hub/services/journey_builder_service.py:1827` |
| `ENABLE_PROMPT_CACHING` | `"true"` | env_flag_getenv | `src/reinvention_ai_integration_hub/services/document_processor.py:47`, `src/reinvention_ai_integration_hub/services/document_processor.py:73` |
| `ENABLE_RESOURCE_ENRICHMENT` | `"true"` | env_flag_getenv | `src/reinvention_ai_integration_hub/services/resource_enrichment_service.py:239` |
| `ENABLE_TOOL_ACTIVITY_TRACKING` | `"false"` | env_flag_getenv | `src/reinvention_ai_integration_hub/core/agentic_orchestrator.py:118` |

