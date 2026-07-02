# Environment — code-analyser-repo-ic1e0gn6

**92 environment variable(s)** documented from settings-class fields, runtime `os.getenv` / `process.env` reads, and `.env.example`-family files.

Each row aggregates every source we found for the variable: the settings-class field (when one exists, with its declared type / default / required / secret flags) and the call-site citations.

| Variable | Type | Default | Required | Secret | Settings class | Citations |
|---|---|---|---|---|---|---|
| `AGENTIC_MODE_ENABLED` | `bool` | `True` |   |   | `src/reinvention_ai_integration_hub/models/tenant_config.py::TenantConfig` | `src/reinvention_ai_integration_hub/models/tenant_config.py:257` |
| `ALLOWED_MODELS` | `Optional[List[str]]` | _unset_ |   |   | `src/reinvention_ai_integration_hub/models/tenant_config.py::TenantConfig` | `src/reinvention_ai_integration_hub/models/tenant_config.py:266` |
| `APPLICABLE_PHASES` | `list[JourneyPhase]` | _unset_ | ✓ |   | `src/reinvention_ai_integration_hub/models/context_builder.py::ContextSourceConfig` | `src/reinvention_ai_integration_hub/models/context_builder.py:146` |
| `APPROVAL_MODE` | `Literal["pre", "post"]` | _unset_ | ✓ |   | `src/execution_service/executor/models.py::HITLStepConfig` | `src/execution_service/executor/models.py:301` |
| `APPROVAL_TIMEOUT_HOURS` | `int` | _unset_ | ✓ |   | `src/execution_service/executor/models.py::HITLStepConfig` | `src/execution_service/executor/models.py:305` |
| `ARC_RETRIEVAL` | `bool` | _unset_ | ✓ |   | `src/reinvention_ai_integration_hub/models/context_builder.py::EnterpriseMemorySourceConfig` | `src/reinvention_ai_integration_hub/models/context_builder.py:111` |
| `ART_MCP_URL` | `str` | `os.getenv("ART_MCP_URL", "http://localhost:8123/mcp")` |   |   | `spikes/HUB-001/backend/app/core/config.py::Settings` | `spikes/HUB-001/backend/app/core/config.py:12` |
| `ASK_MODE` | `bool` | _unset_ | ✓ |   | `src/reinvention_ai_integration_hub/models/context_builder.py::ContextSourceConfig` | `src/reinvention_ai_integration_hub/models/context_builder.py:133` |
| `ASK_MODE_CONFIG` | `Optional[AskModeConfig]` | _unset_ |   |   | `src/reinvention_ai_integration_hub/models/tenant_config.py::TenantConfig` | `src/reinvention_ai_integration_hub/models/tenant_config.py:278` |
| `AUTH_AUDIENCE` | `str` | _unset_ | ✓ |   | `src/reinvention_ai_integration_hub/models/context_builder.py::EnterpriseMemorySourceConfig` | `src/reinvention_ai_integration_hub/models/context_builder.py:87` |
| `BACKEND_URL` | `Optional[str]` | `os.getenv("BACKEND_URL", "http://localhost:8000")` |   |   | `spikes/HUB-001/backend/app/core/config.py::Settings` | `spikes/HUB-001/backend/app/core/config.py:11` |
| `BASE_URL` | `str` | _unset_ | ✓ |   | `src/reinvention_ai_integration_hub/models/context_builder.py::EnterpriseMemorySourceConfig` | `src/reinvention_ai_integration_hub/models/context_builder.py:68` |
| `CHAT_CONTEXT` | `ProjectContextConfig` | _unset_ | ✓ |   | `src/reinvention_ai_integration_hub/models/context_builder.py::ContextBuilderConfig` | `src/reinvention_ai_integration_hub/models/context_builder.py:287` |
| `CHUNK_LIMIT` | `int` | _unset_ | ✓ |   | `src/reinvention_ai_integration_hub/models/context_builder.py::EnterpriseMemorySourceConfig` | `src/reinvention_ai_integration_hub/models/context_builder.py:97` |
| `CLASSIFICATION_CONTEXT` | `str` | _unset_ | ✓ |   | `src/reinvention_ai_integration_hub/models/context_builder.py::EnterpriseMemorySourceConfig` | `src/reinvention_ai_integration_hub/models/context_builder.py:76` |
| `CONSUMER_GROUP_ID` | `str` | `os.getenv(` |   |   | `spikes/HUB-004/config.py::KafkaConfig` | `spikes/HUB-004/config.py:30` |
| `CONTEXT_SOURCES` | `list[ContextSourceConfig]` | _unset_ | ✓ |   | `src/reinvention_ai_integration_hub/models/context_builder.py::ContextBuilderConfig` | `src/reinvention_ai_integration_hub/models/context_builder.py:276` |
| `DEFAULT_MAX_TOKENS` | `int` | `1000` |   |   | `src/reinvention_ai_integration_hub/services/litellm_service/config.py::Config` | `src/reinvention_ai_integration_hub/services/litellm_service/config.py:28` |
| `DEFAULT_MODEL` | `str` | `'gpt-3.5-turbo'` |   |   | `src/reinvention_ai_integration_hub/services/litellm_service/config.py::Config` | `src/reinvention_ai_integration_hub/services/litellm_service/config.py:26` |
| `DEFAULT_TEMPERATURE` | `float` | `0.7` |   |   | `src/reinvention_ai_integration_hub/services/litellm_service/config.py::Config` | `src/reinvention_ai_integration_hub/services/litellm_service/config.py:27` |
| `ENABLED` | `bool` | `True` | ✓ |   | `src/reinvention_ai_integration_hub/models/tenant_config.py::WorkflowAskModeConfig` | `src/reinvention_ai_integration_hub/models/context_builder.py:129`, `src/reinvention_ai_integration_hub/models/context_builder.py:238`, `src/reinvention_ai_integration_hub/models/context_builder.py:255`, `src/reinvention_ai_integration_hub/models/tenant_config.py:12`, `src/reinvention_ai_integration_hub/models/tenant_config.py:47` |
| `ENABLE_FALLBACK_AGENT` | `bool` | `True` |   |   | `src/reinvention_ai_integration_hub/models/tenant_config.py::TenantConfig` | `src/reinvention_ai_integration_hub/models/tenant_config.py:246` |
| `ENABLE_SECONDARY_AGENTS` | `bool` | `True` |   |   | `src/reinvention_ai_integration_hub/models/tenant_config.py::TenantConfig` | `src/reinvention_ai_integration_hub/models/tenant_config.py:250` |
| `ENTERPRISE_MEMORY` | `EnterpriseMemorySourceConfig` | _unset_ | ✓ |   | `src/reinvention_ai_integration_hub/models/context_builder.py::ProjectContextConfig` | `src/reinvention_ai_integration_hub/models/context_builder.py:182`, `src/reinvention_ai_integration_hub/models/context_builder.py:242` |
| `EVENT_SOURCE` | `str | None` | _unset_ |   |   | `src/reinvention_ai_integration_hub/models/context_builder.py::ContextSourceConfig` | `src/reinvention_ai_integration_hub/models/context_builder.py:173` |
| `FALLBACK_AGENT_ID` | `Optional[str]` | `None` |   |   | `src/reinvention_ai_integration_hub/models/tenant_config.py::TenantConfig` | `src/reinvention_ai_integration_hub/models/tenant_config.py:247` |
| `FALLBACK_TO_LLM_ONLY` | `bool` | _unset_ | ✓ |   | `src/reinvention_ai_integration_hub/models/context_builder.py::ContextBuilderConfig` | `src/reinvention_ai_integration_hub/models/context_builder.py:268` |
| `GENERAL_SOURCE` | `str` | _unset_ | ✓ |   | `src/reinvention_ai_integration_hub/models/tenant_config.py::AskModeConfig` | `src/reinvention_ai_integration_hub/models/tenant_config.py:13` |
| `GENWIZARD_MCP_URL` | `str` | `os.getenv("GENWIZARD_MCP_URL", "http://localhost:8124/mcp")` |   |   | `spikes/HUB-001/backend/app/core/config.py::Settings` | `spikes/HUB-001/backend/app/core/config.py:13` |
| `HTTP_CONFIG` | `Optional[Dict[str, Any]]` | _unset_ |   |   | `src/reinvention_ai_integration_hub/models/agent_registry.py::RuntimeConfig` | `src/reinvention_ai_integration_hub/models/agent_registry.py:98` |
| `INPUT_SCHEMA` | `Optional[Dict[str, Any]]` | _unset_ |   |   | `src/reinvention_ai_integration_hub/models/agent_registry.py::RuntimeConfig` | `src/reinvention_ai_integration_hub/models/agent_registry.py:101` |
| `KAFKA_BOOTSTRAP_SERVERS` | `str` | `os.getenv(` |   |   | `spikes/HUB-004/config.py::KafkaConfig` | `event-library/src/event_library/config.py:5`, `spikes/HUB-001/backend/app/core/config.py:17`, `spikes/HUB-004/config.py:12` |
| `KAFKA_ENABLED` | `bool` | `os.getenv("KAFKA_ENABLED", "true").lower() == "true"` |   |   | `spikes/HUB-004/config.py::KafkaConfig` | `spikes/HUB-001/backend/app/core/config.py:25`, `spikes/HUB-004/config.py:36` |
| `KAFKA_TOPIC_PREFIX` | `str` | `"events"` |   |   | `event-library/src/event_library/config.py::Settings` | `event-library/src/event_library/config.py:6` |
| `LANGUAGE` | `str` | _unset_ | ✓ |   | `src/reinvention_ai_integration_hub/models/context_builder.py::EnterpriseMemorySourceConfig` | `src/reinvention_ai_integration_hub/models/context_builder.py:83` |
| `LITELLM_API_KEY` | `Optional[str]` | `***` |   | 🔒 | `src/reinvention_ai_integration_hub/models/tenant_config.py::TenantConfig` | `src/reinvention_ai_integration_hub/models/tenant_config.py:149` |
| `LITELLM_PROXY_URL` | `str` | _unset_ | ✓ |   | `src/reinvention_ai_integration_hub/models/tenant_config.py::TenantConfig` | `src/reinvention_ai_integration_hub/models/tenant_config.py:148` |
| `LLM_CACHE_CONFIG` | `Optional[LlmCacheConfig]` | _unset_ |   |   | `src/reinvention_ai_integration_hub/models/tenant_config.py::TenantConfig` | `src/reinvention_ai_integration_hub/models/tenant_config.py:155` |
| `LLM_CACHE_ENABLED` | `Optional[bool]` | _unset_ |   |   | `src/reinvention_ai_integration_hub/models/tenant_config.py::TenantConfig` | `src/reinvention_ai_integration_hub/models/tenant_config.py:78`, `src/reinvention_ai_integration_hub/models/tenant_config.py:164` |
| `LLM_CACHE_KEY_PREFIX` | `Optional[str]` | _unset_ |   |   | `src/reinvention_ai_integration_hub/models/tenant_config.py::TenantConfig` | `src/reinvention_ai_integration_hub/models/tenant_config.py:114`, `src/reinvention_ai_integration_hub/models/tenant_config.py:200` |
| `LLM_CACHE_TTL_SECONDS` | `Optional[int]` | _unset_ |   |   | `src/reinvention_ai_integration_hub/models/tenant_config.py::TenantConfig` | `src/reinvention_ai_integration_hub/models/tenant_config.py:106`, `src/reinvention_ai_integration_hub/models/tenant_config.py:192` |
| `LLM_SEMANTIC_CACHE_DISTANCE_THRESHOLD` | `Optional[float]` | _unset_ |   |   | `src/reinvention_ai_integration_hub/models/tenant_config.py::TenantConfig` | `src/reinvention_ai_integration_hub/models/tenant_config.py:90`, `src/reinvention_ai_integration_hub/models/tenant_config.py:176` |
| `LLM_SEMANTIC_CACHE_ENABLED` | `Optional[bool]` | _unset_ |   |   | `src/reinvention_ai_integration_hub/models/tenant_config.py::TenantConfig` | `src/reinvention_ai_integration_hub/models/tenant_config.py:82`, `src/reinvention_ai_integration_hub/models/tenant_config.py:168` |
| `LLM_SEMANTIC_CACHE_INDEX` | `Optional[str]` | _unset_ |   |   | `src/reinvention_ai_integration_hub/models/tenant_config.py::TenantConfig` | `src/reinvention_ai_integration_hub/models/tenant_config.py:86`, `src/reinvention_ai_integration_hub/models/tenant_config.py:172` |
| `LLM_SEMANTIC_CACHE_MIN_TEXT_LEN` | `Optional[int]` | _unset_ |   |   | `src/reinvention_ai_integration_hub/models/tenant_config.py::TenantConfig` | `src/reinvention_ai_integration_hub/models/tenant_config.py:94`, `src/reinvention_ai_integration_hub/models/tenant_config.py:180` |
| `LLM_SEMANTIC_DEBUG_TOP_K` | `Optional[int]` | _unset_ |   |   | `src/reinvention_ai_integration_hub/models/tenant_config.py::TenantConfig` | `src/reinvention_ai_integration_hub/models/tenant_config.py:98`, `src/reinvention_ai_integration_hub/models/tenant_config.py:184` |
| `LLM_SEMANTIC_EMBEDDING_DIMS` | `Optional[int]` | _unset_ |   |   | `src/reinvention_ai_integration_hub/models/tenant_config.py::TenantConfig` | `src/reinvention_ai_integration_hub/models/tenant_config.py:118`, `src/reinvention_ai_integration_hub/models/tenant_config.py:204` |
| `LLM_SEMANTIC_EMBEDDING_MAX_CHARS` | `Optional[int]` | _unset_ |   |   | `src/reinvention_ai_integration_hub/models/tenant_config.py::TenantConfig` | `src/reinvention_ai_integration_hub/models/tenant_config.py:122`, `src/reinvention_ai_integration_hub/models/tenant_config.py:208` |
| `LLM_SEMANTIC_EMBEDDING_TIMEOUT_SECONDS` | `Optional[int]` | _unset_ |   |   | `src/reinvention_ai_integration_hub/models/tenant_config.py::TenantConfig` | `src/reinvention_ai_integration_hub/models/tenant_config.py:102`, `src/reinvention_ai_integration_hub/models/tenant_config.py:188` |
| `LLM_SEMANTIC_RERANK_ENABLED` | `Optional[bool]` | _unset_ |   |   | `src/reinvention_ai_integration_hub/models/tenant_config.py::TenantConfig` | `src/reinvention_ai_integration_hub/models/tenant_config.py:126`, `src/reinvention_ai_integration_hub/models/tenant_config.py:212` |
| `LLM_SEMANTIC_RERANK_MODEL` | `Optional[str]` | _unset_ |   |   | `src/reinvention_ai_integration_hub/models/tenant_config.py::TenantConfig` | `src/reinvention_ai_integration_hub/models/tenant_config.py:130`, `src/reinvention_ai_integration_hub/models/tenant_config.py:216` |
| `LLM_SEMANTIC_RERANK_TIMEOUT_SECONDS` | `Optional[int]` | _unset_ |   |   | `src/reinvention_ai_integration_hub/models/tenant_config.py::TenantConfig` | `src/reinvention_ai_integration_hub/models/tenant_config.py:138`, `src/reinvention_ai_integration_hub/models/tenant_config.py:224` |
| `LLM_SEMANTIC_RERANK_TOP_K` | `Optional[int]` | _unset_ |   |   | `src/reinvention_ai_integration_hub/models/tenant_config.py::TenantConfig` | `src/reinvention_ai_integration_hub/models/tenant_config.py:134`, `src/reinvention_ai_integration_hub/models/tenant_config.py:220` |
| `LOG_FORMAT` | `str` | `'%(asctime)s - %(name)s - %(levelname)s - %(message)s'` |   |   | `src/reinvention_ai_integration_hub/services/litellm_service/config.py::Config` | `src/reinvention_ai_integration_hub/services/litellm_service/config.py:32` |
| `LOG_LEVEL` | `str` | `os.getenv('LOG_LEVEL', 'INFO')` |   |   | `src/reinvention_ai_integration_hub/services/litellm_service/config.py::Config` | `src/reinvention_ai_integration_hub/models/tenant_config.py:73`, `src/reinvention_ai_integration_hub/models/tenant_config.py:159`, `src/reinvention_ai_integration_hub/services/litellm_service/config.py:31` |
| `MANIFEST_EVENTS_TOPIC` | `str` | `os.getenv(` |   |   | `spikes/HUB-004/config.py::KafkaConfig` | `spikes/HUB-004/config.py:24` |
| `MAX_AGENTIC_ITERATIONS` | `int` | _unset_ | ✓ |   | `src/reinvention_ai_integration_hub/models/tenant_config.py::TenantConfig` | `src/reinvention_ai_integration_hub/models/tenant_config.py:254` |
| `MAX_CONTEXT_CHARS` | `int` | _unset_ | ✓ |   | `src/reinvention_ai_integration_hub/models/tenant_config.py::WorkflowAskModeConfig` | `src/reinvention_ai_integration_hub/models/context_builder.py:263`, `src/reinvention_ai_integration_hub/models/tenant_config.py:60` |
| `MAX_SECONDARY_AGENTS` | `int` | `3` |   |   | `src/reinvention_ai_integration_hub/models/tenant_config.py::TenantConfig` | `src/reinvention_ai_integration_hub/models/tenant_config.py:251` |
| `MCP_ALLOWED_TOOLS` | `List[str]` | _unset_ | ✓ |   | `src/reinvention_ai_integration_hub/models/tenant_config.py::TenantConfig` | `src/reinvention_ai_integration_hub/models/tenant_config.py:237` |
| `MCP_SERVER_URLS` | `List[str]` | _unset_ | ✓ |   | `src/reinvention_ai_integration_hub/models/tenant_config.py::TenantConfig` | `src/reinvention_ai_integration_hub/models/tenant_config.py:228` |
| `METHOD_ONE_RETRIEVAL` | `bool` | _unset_ | ✓ |   | `src/reinvention_ai_integration_hub/models/context_builder.py::EnterpriseMemorySourceConfig` | `src/reinvention_ai_integration_hub/models/context_builder.py:107` |
| `MODEL` | `Optional[str]` | _unset_ |   |   | `src/reinvention_ai_integration_hub/models/tenant_config.py::WorkflowAskModeConfig` | `src/reinvention_ai_integration_hub/models/tenant_config.py:56` |
| `NAME` | `str` | _unset_ | ✓ |   | `src/reinvention_ai_integration_hub/models/context_builder.py::ContextSourceConfig` | `src/reinvention_ai_integration_hub/models/context_builder.py:125` |
| `OUTPUT_SCHEMA` | `Optional[Dict[str, Any]]` | _unset_ |   |   | `src/reinvention_ai_integration_hub/models/agent_registry.py::RuntimeConfig` | `src/reinvention_ai_integration_hub/models/agent_registry.py:104` |
| `PRIORITY` | `int` | _unset_ | ✓ |   | `src/reinvention_ai_integration_hub/models/context_builder.py::ContextSourceConfig` | `src/reinvention_ai_integration_hub/models/context_builder.py:141` |
| `PROJECT_CONTEXT` | `ProjectContextConfig` | _unset_ | ✓ |   | `src/reinvention_ai_integration_hub/models/context_builder.py::ContextBuilderConfig` | `src/reinvention_ai_integration_hub/models/context_builder.py:280` |
| `PROMPT` | `str | None` | _unset_ |   |   | `src/execution_service/executor/models.py::HITLStepConfig` | `src/execution_service/executor/models.py:309` |
| `PROTOCOL` | `str` | _unset_ | ✓ |   | `src/reinvention_ai_integration_hub/models/agent_registry.py::RuntimeConfig` | `src/reinvention_ai_integration_hub/models/agent_registry.py:97` |
| `PROXY_API_KEY` | `str` | `***` |   | 🔒 | `src/reinvention_ai_integration_hub/services/litellm_service/config.py::Config` | `src/reinvention_ai_integration_hub/services/litellm_service/config.py:22` |
| `PROXY_TIMEOUT` | `int` | `int(os.getenv('LITELLM_PROXY_TIMEOUT', '120'))` |   |   | `src/reinvention_ai_integration_hub/services/litellm_service/config.py::Config` | `src/reinvention_ai_integration_hub/services/litellm_service/config.py:23` |
| `PROXY_URL` | `str` | `os.getenv('LITELLM_PROXY_URL', 'http://localhost:4000')` |   |   | `src/reinvention_ai_integration_hub/services/litellm_service/config.py::Config` | `src/reinvention_ai_integration_hub/services/litellm_service/config.py:21` |
| `REDIS_URL` | `Optional[str]` | _unset_ |   |   | `src/reinvention_ai_integration_hub/models/tenant_config.py::TenantConfig` | `src/reinvention_ai_integration_hub/models/tenant_config.py:110`, `src/reinvention_ai_integration_hub/models/tenant_config.py:196` |
| `REQUIRES_APPROVAL` | `bool` | _unset_ | ✓ |   | `src/execution_service/executor/models.py::HITLStepConfig` | `src/execution_service/executor/models.py:298` |
| `REQUIRES_SYNTHESIS` | `bool` | _unset_ | ✓ |   | `src/reinvention_ai_integration_hub/models/context_builder.py::ContextSourceConfig` | `src/reinvention_ai_integration_hub/models/context_builder.py:153` |
| `RETRIEVAL_STRATEGY` | `RetrievalStrategy` | _unset_ | ✓ |   | `src/reinvention_ai_integration_hub/models/context_builder.py::ContextBuilderConfig` | `src/reinvention_ai_integration_hub/models/context_builder.py:259` |
| `RETRIEVAL_TRIGGERS` | `RetrievalTriggers` | _unset_ | ✓ |   | `src/reinvention_ai_integration_hub/models/context_builder.py::ContextBuilderConfig` | `src/reinvention_ai_integration_hub/models/context_builder.py:272` |
| `SCHEMA_REGISTRY_URL` | `str` | `os.getenv(` |   |   | `spikes/HUB-004/config.py::KafkaConfig` | `spikes/HUB-001/backend/app/core/config.py:21`, `spikes/HUB-004/config.py:18` |
| `SDK_API_KEYS` | `Dict[str, str]` | `{` |   |   | `src/reinvention_ai_integration_hub/services/litellm_service/config.py::Config` | `src/reinvention_ai_integration_hub/services/litellm_service/config.py:13` |
| `SEMANTIC_CACHE_EMBEDDING_MODEL` | `Optional[str]` | _unset_ |   |   | `src/reinvention_ai_integration_hub/models/tenant_config.py::TenantConfig` | `src/reinvention_ai_integration_hub/models/tenant_config.py:69`, `src/reinvention_ai_integration_hub/models/tenant_config.py:151` |
| `SIMILARITY_PERCENTAGE` | `int` | _unset_ | ✓ |   | `src/reinvention_ai_integration_hub/models/context_builder.py::EnterpriseMemorySourceConfig` | `src/reinvention_ai_integration_hub/models/context_builder.py:91` |
| `SKILL` | `str | None` | _unset_ |   |   | `src/reinvention_ai_integration_hub/models/context_builder.py::ContextSourceConfig` | `src/reinvention_ai_integration_hub/models/context_builder.py:161` |
| `SOURCE_CONFIG` | `dict[str, Any]` | _unset_ | ✓ |   | `src/reinvention_ai_integration_hub/models/tenant_config.py::WorkflowAskModeConfig` | `src/reinvention_ai_integration_hub/models/tenant_config.py:52` |
| `SOURCE_TYPE` | `str` | _unset_ | ✓ |   | `src/reinvention_ai_integration_hub/models/tenant_config.py::WorkflowAskModeConfig` | `src/reinvention_ai_integration_hub/models/tenant_config.py:48` |
| `SYNOPS_MCP_URL` | `str` | `os.getenv("SYNOPS_MCP_URL", "http://localhost:8125/mcp")` |   |   | `spikes/HUB-001/backend/app/core/config.py::Settings` | `spikes/HUB-001/backend/app/core/config.py:14` |
| `TENANT_ID` | `str` | _unset_ | ✓ |   | `src/reinvention_ai_integration_hub/models/tenant_config.py::TenantConfig` | `src/reinvention_ai_integration_hub/models/context_builder.py:72`, `src/reinvention_ai_integration_hub/models/tenant_config.py:146` |
| `TENANT_NAME` | `str` | _unset_ | ✓ |   | `src/reinvention_ai_integration_hub/models/tenant_config.py::TenantConfig` | `src/reinvention_ai_integration_hub/models/tenant_config.py:147` |
| `TIMEOUT` | `int` | _unset_ | ✓ |   | `src/reinvention_ai_integration_hub/models/context_builder.py::EnterpriseMemorySourceConfig` | `src/reinvention_ai_integration_hub/models/context_builder.py:102` |
| `TOOLS_REQUIRING_APPROVAL` | `list[str]` | _unset_ | ✓ |   | `src/reinvention_ai_integration_hub/models/tenant_config.py::TenantConfig` | `src/reinvention_ai_integration_hub/models/tenant_config.py:258` |
| `TYPE` | `str` | _unset_ | ✓ |   | `src/reinvention_ai_integration_hub/models/agent_registry.py::RuntimeConfig` | `src/reinvention_ai_integration_hub/models/agent_registry.py:94` |
| `WORKFLOW_ASK_MODE_CONFIG` | `Optional[WorkflowAskModeConfig]` | _unset_ |   |   | `src/reinvention_ai_integration_hub/models/tenant_config.py::TenantConfig` | `src/reinvention_ai_integration_hub/models/tenant_config.py:272` |
| `WORKFLOW_SOURCE` | `str` | _unset_ | ✓ |   | `src/reinvention_ai_integration_hub/models/tenant_config.py::AskModeConfig` | `src/reinvention_ai_integration_hub/models/tenant_config.py:20` |

## Settings classes

### `event-library/src/event_library/config.py::Settings` (pydantic_base_settings)

**2 field(s)** declared at `event-library/src/event_library/config.py:5`.

### `spikes/HUB-001/backend/app/core/config.py::Settings` (plain_class)

**7 field(s)** declared at `spikes/HUB-001/backend/app/core/config.py:11`.

### `spikes/HUB-003/temporal_executor/config.py::TemporalConfig` (dataclass)

**7 field(s)** declared at `spikes/HUB-003/temporal_executor/config.py:12`.

### `spikes/HUB-004/config.py::KafkaConfig` (plain_class)

**5 field(s)** declared at `spikes/HUB-004/config.py:12`.

### `src/execution_service/executor/models.py::HITLStepConfig` (pydantic_base_model)

**4 field(s)** declared at `src/execution_service/executor/models.py:298`.

### `src/reinvention_ai_integration_hub/models/agent_registry.py::RuntimeConfig` (pydantic_base_model)

**5 field(s)** declared at `src/reinvention_ai_integration_hub/models/agent_registry.py:94`.

### `src/reinvention_ai_integration_hub/models/context_builder.py::ContextBuilderConfig` (pydantic_base_model)

**8 field(s)** declared at `src/reinvention_ai_integration_hub/models/context_builder.py:255`.

### `src/reinvention_ai_integration_hub/models/context_builder.py::ContextSourceConfig` (pydantic_base_model)

**9 field(s)** declared at `src/reinvention_ai_integration_hub/models/context_builder.py:125`.

### `src/reinvention_ai_integration_hub/models/context_builder.py::EnterpriseMemorySourceConfig` (pydantic_base_model)

**10 field(s)** declared at `src/reinvention_ai_integration_hub/models/context_builder.py:68`.

### `src/reinvention_ai_integration_hub/models/context_builder.py::ProjectContextConfig` (pydantic_base_model)

**2 field(s)** declared at `src/reinvention_ai_integration_hub/models/context_builder.py:238`.

### `src/reinvention_ai_integration_hub/models/tenant_config.py::AskModeConfig` (pydantic_base_model)

**3 field(s)** declared at `src/reinvention_ai_integration_hub/models/tenant_config.py:12`.

### `src/reinvention_ai_integration_hub/models/tenant_config.py::LlmCacheConfig` (pydantic_base_model)

**18 field(s)** declared at `src/reinvention_ai_integration_hub/models/tenant_config.py:69`.

### `src/reinvention_ai_integration_hub/models/tenant_config.py::TenantConfig` (pydantic_base_model)

**35 field(s)** declared at `src/reinvention_ai_integration_hub/models/tenant_config.py:146`.

### `src/reinvention_ai_integration_hub/models/tenant_config.py::WorkflowAskModeConfig` (pydantic_base_model)

**5 field(s)** declared at `src/reinvention_ai_integration_hub/models/tenant_config.py:47`.

### `src/reinvention_ai_integration_hub/services/litellm_service/config.py::Config` (plain_class)

**9 field(s)** declared at `src/reinvention_ai_integration_hub/services/litellm_service/config.py:13`.

### `src/reinvention_ai_integration_hub/services/redis_llm_cache_service.py::_TenantCacheSettings` (dataclass)

**16 field(s)** declared at `src/reinvention_ai_integration_hub/services/redis_llm_cache_service.py:49`.

