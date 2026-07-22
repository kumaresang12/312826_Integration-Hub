# Multi-tenant enterprise AI agent orchestration and workflow execution (LLM chat completions, Temporal-backed journey execution, MCP/A2A tool integration) Documentation — Doc coverage (per-symbol)

Every public, documentable symbol in non-test files, with a 'Has docstring?' verdict. Languages whose docstrings live **before** the declaration (JSDoc, Javadoc, Rustdoc, Go doc) aren't detectable from the chunk text alone — the parser hands us the declaration without the preceding comment block. Those rows are reported as **undetected**, never as undocumented, so the page never lies about coverage.

| Signal | Value |
|---|---|
| Public documentable symbols | 1255 |
| Detection-supported (Python today) | 1255 |
| Documented | 1076 |
| Undocumented | 179 |
| Undetected (language-limited) | 0 |
| Coverage ratio (over detected) | 85% (1076/1255) |

## Symbols by module (detection-supported only)

Undocumented symbols within each module render first (the 'go fix this' priority).

### `/`

_4 symbol(s); 1 documented (25% (1/4))._

| Symbol | Kind | Has docstring? | Source |
|---|---|---|---|
| `check_temporal` | `function` | ❌ no | `start_execution_service.py:49` |
| `shutdown` | `function` | ❌ no | `start_execution_service.py:109` |
| `startup` | `function` | ❌ no | `start_execution_service.py:103` |
| `check_temporal` | `function` | ✅ yes | `start_server.py:44` |

### `db_configration`

_8 symbol(s); 7 documented (87% (7/8))._

| Symbol | Kind | Has docstring? | Source |
|---|---|---|---|
| `main` | `function` | ❌ no | `db_configration/setup_database.py:480` |
| `check_dependencies` | `function` | ✅ yes | `db_configration/setup_database.py:73` |
| `create_database_if_not_exists` | `function` | ✅ yes | `db_configration/setup_database.py:106` |
| `get_db_config` | `function` | ✅ yes | `db_configration/setup_database.py:50` |
| `load_env_file` | `function` | ✅ yes | `db_configration/setup_database.py:29` |
| `load_sample_data` | `function` | ✅ yes | `db_configration/setup_database.py:194` |
| `run_schema` | `function` | ✅ yes | `db_configration/setup_database.py:136` |
| `test_connection` | `function` | ✅ yes | `db_configration/setup_database.py:87` |

### `event-library/src/event_library`

_11 symbol(s); 7 documented (63% (7/11))._

| Symbol | Kind | Has docstring? | Source |
|---|---|---|---|
| `Config` | `class` | ❌ no | `event-library/src/event_library/config.py:8` |
| `KafkaEventService` | `class` | ❌ no | `event-library/src/event_library/event_service.py:206` |
| `Settings` | `class` | ❌ no | `event-library/src/event_library/config.py:4` |
| `close` | `function` | ❌ no | `event-library/src/event_library/publish_service.py:192` |
| `EventContext` | `class` | ✅ yes | `event-library/src/event_library/event_service.py:24` |
| `KafkaEvent` | `class` | ✅ yes | `event-library/src/event_library/event_service.py:58` |
| `KafkaPublishService` | `class` | ✅ yes | `event-library/src/event_library/publish_service.py:74` |
| `emit` | `function` | ✅ yes | `event-library/src/event_library/event_service.py:243` |
| `event_context_from_jwt` | `function` | ✅ yes | `event-library/src/event_library/event_service.py:293` |
| `publish` | `function` | ✅ yes | `event-library/src/event_library/publish_service.py:134` |
| `send_event` | `function` | ✅ yes | `event-library/src/event_library/__init__.py:78` |

### `migrations`

_2 symbol(s); 2 documented (100% (2/2))._

| Symbol | Kind | Has docstring? | Source |
|---|---|---|---|
| `run_migrations_offline` | `function` | ✅ yes | `migrations/env.py:50` |
| `run_migrations_online` | `function` | ✅ yes | `migrations/env.py:67` |

### `migrations/versions`

_20 symbol(s); 16 documented (80% (16/20))._

| Symbol | Kind | Has docstring? | Source |
|---|---|---|---|
| `downgrade` | `function` | ❌ no | `migrations/versions/0002_seed_baseline_data.py:302` |
| `downgrade` | `function` | ❌ no | `migrations/versions/e5a1b3c7d9f2_update_reverseeng_output_schema.py:298` |
| `upgrade` | `function` | ❌ no | `migrations/versions/0002_seed_baseline_data.py:90` |
| `upgrade` | `function` | ❌ no | `migrations/versions/e5a1b3c7d9f2_update_reverseeng_output_schema.py:288` |
| `downgrade` | `function` | ✅ yes | `migrations/versions/0001_baseline_schema.py:109` |
| `downgrade` | `function` | ✅ yes | `migrations/versions/0287d6e5a1a1_update_redis_url_in_dev01.py:131` |
| `downgrade` | `function` | ✅ yes | `migrations/versions/6f4d9b2c1e10_update_semantic_rerank_and_embedding_config.py:161` |
| `downgrade` | `function` | ✅ yes | `migrations/versions/aeaf145a9a65_update_input_and_output_schema_for_code_.py:180` |
| `downgrade` | `function` | ✅ yes | `migrations/versions/b7a4c2d9e8f1_update_semantic_cache_tuning_config.py:133` |
| `downgrade` | `function` | ✅ yes | `migrations/versions/c3f8a1d2e9b4_update_reverseeng_input_schema_and_enable.py:407` |
| `downgrade` | `function` | ✅ yes | `migrations/versions/d9e4f7a6c8b2_update_semantic_rerank_model.py:96` |
| `downgrade` | `function` | ✅ yes | `migrations/versions/e5b2a7f3d1c6_remove_qwen_from_allowed_models.py:110` |
| `upgrade` | `function` | ✅ yes | `migrations/versions/0001_baseline_schema.py:22` |
| `upgrade` | `function` | ✅ yes | `migrations/versions/0287d6e5a1a1_update_redis_url_in_dev01.py:106` |
| `upgrade` | `function` | ✅ yes | `migrations/versions/6f4d9b2c1e10_update_semantic_rerank_and_embedding_config.py:100` |
| `upgrade` | `function` | ✅ yes | `migrations/versions/aeaf145a9a65_update_input_and_output_schema_for_code_.py:152` |
| `upgrade` | `function` | ✅ yes | `migrations/versions/b7a4c2d9e8f1_update_semantic_cache_tuning_config.py:90` |
| `upgrade` | `function` | ✅ yes | `migrations/versions/c3f8a1d2e9b4_update_reverseeng_input_schema_and_enable.py:383` |
| `upgrade` | `function` | ✅ yes | `migrations/versions/d9e4f7a6c8b2_update_semantic_rerank_model.py:88` |
| `upgrade` | `function` | ✅ yes | `migrations/versions/e5b2a7f3d1c6_remove_qwen_from_allowed_models.py:102` |

### `scripts`

_1 symbol(s); 1 documented (100% (1/1))._

| Symbol | Kind | Has docstring? | Source |
|---|---|---|---|
| `check_migration_state` | `function` | ✅ yes | `scripts/check_migration_state.py:23` |

### `spikes/HUB-001/backend`

_2 symbol(s); 1 documented (50% (1/2))._

| Symbol | Kind | Has docstring? | Source |
|---|---|---|---|
| `main` | `function` | ❌ no | `spikes/HUB-001/backend/run_journey.py:20` |
| `check_workflows` | `function` | ✅ yes | `spikes/HUB-001/backend/check_workflows.py:13` |

### `spikes/HUB-001/backend/app/core`

_1 symbol(s); 1 documented (100% (1/1))._

| Symbol | Kind | Has docstring? | Source |
|---|---|---|---|
| `Settings` | `class` | ✅ yes | `spikes/HUB-001/backend/app/core/config.py:8` |

### `spikes/HUB-001/backend/app/schemas`

_19 symbol(s); 14 documented (73% (14/19))._

| Symbol | Kind | Has docstring? | Source |
|---|---|---|---|
| `Config` | `class` | ❌ no | `spikes/HUB-001/backend/app/schemas/events.py:17` |
| `Config` | `class` | ❌ no | `spikes/HUB-001/backend/app/schemas/events.py:45` |
| `Config` | `class` | ❌ no | `spikes/HUB-001/backend/app/schemas/plan_schema.py:16` |
| `Config` | `class` | ❌ no | `spikes/HUB-001/backend/app/schemas/plan_schema.py:37` |
| `Config` | `class` | ❌ no | `spikes/HUB-001/backend/app/schemas/plan_schema.py:56` |
| `BaseEvent` | `class` | ✅ yes | `spikes/HUB-001/backend/app/schemas/events.py:38` |
| `CorrelationIds` | `class` | ✅ yes | `spikes/HUB-001/backend/app/schemas/events.py:10` |
| `JourneyEvent` | `class` | ✅ yes | `spikes/HUB-001/backend/app/schemas/events.py:61` |
| `Plan` | `class` | ✅ yes | `spikes/HUB-001/backend/app/schemas/plan_schema.py:48` |
| `PlanMetadata` | `class` | ✅ yes | `spikes/HUB-001/backend/app/schemas/plan_schema.py:30` |
| `Step` | `class` | ✅ yes | `spikes/HUB-001/backend/app/schemas/plan_schema.py:8` |
| `StepEvent` | `class` | ✅ yes | `spikes/HUB-001/backend/app/schemas/events.py:122` |
| `create_completed` | `function` | ✅ yes | `spikes/HUB-001/backend/app/schemas/events.py:85` |
| `create_completed` | `function` | ✅ yes | `spikes/HUB-001/backend/app/schemas/events.py:148` |
| `create_failed` | `function` | ✅ yes | `spikes/HUB-001/backend/app/schemas/events.py:103` |
| `create_failed` | `function` | ✅ yes | `spikes/HUB-001/backend/app/schemas/events.py:172` |
| `create_started` | `function` | ✅ yes | `spikes/HUB-001/backend/app/schemas/events.py:65` |
| `create_started` | `function` | ✅ yes | `spikes/HUB-001/backend/app/schemas/events.py:126` |
| `to_dict` | `function` | ✅ yes | `spikes/HUB-001/backend/app/schemas/plan_schema.py:78` |

### `spikes/HUB-001/backend/app/services`

_36 symbol(s); 33 documented (91% (33/36))._

| Symbol | Kind | Has docstring? | Source |
|---|---|---|---|
| `JourneyWorkflow` | `class` | ❌ no | `spikes/HUB-001/backend/app/services/journey_workflow.py:28` |
| `run` | `function` | ❌ no | `spikes/HUB-001/backend/app/services/journey_workflow.py:100` |
| `run_journey_worker` | `function` | ❌ no | `spikes/HUB-001/backend/app/services/temporal_worker_journey.py:61` |
| `AggregateActivity` | `class` | ✅ yes | `spikes/HUB-001/backend/app/services/temporal_activities.py:262` |
| `ArtClient` | `class` | ✅ yes | `spikes/HUB-001/backend/app/services/mcp_client.py:10` |
| `ConnectorActivity` | `class` | ✅ yes | `spikes/HUB-001/backend/app/services/temporal_activities.py:227` |
| `GenWizardClient` | `class` | ✅ yes | `spikes/HUB-001/backend/app/services/mcp_client.py:41` |
| `PlanExecutionWorkflow` | `class` | ✅ yes | `spikes/HUB-001/backend/app/services/temporal_workflow.py:15` |
| `StepExecutionActivity` | `class` | ✅ yes | `spikes/HUB-001/backend/app/services/temporal_activities.py:16` |
| `SynOpsClient` | `class` | ✅ yes | `spikes/HUB-001/backend/app/services/mcp_client.py:74` |
| `TemporalWorker` | `class` | ✅ yes | `spikes/HUB-001/backend/app/services/temporal_worker.py:22` |
| `TemporalWorkflowClient` | `class` | ✅ yes | `spikes/HUB-001/backend/app/services/temporal_client.py:13` |
| `ToolActivity` | `class` | ✅ yes | `spikes/HUB-001/backend/app/services/temporal_activities.py:201` |
| `close` | `function` | ✅ yes | `spikes/HUB-001/backend/app/services/temporal_client.py:131` |
| `connect` | `function` | ✅ yes | `spikes/HUB-001/backend/app/services/temporal_client.py:35` |
| `connect` | `function` | ✅ yes | `spikes/HUB-001/backend/app/services/temporal_worker.py:48` |
| `download_artifacts` | `function` | ✅ yes | `spikes/HUB-001/backend/app/services/mcp_client.py:59` |
| `emit` | `function` | ✅ yes | `spikes/HUB-001/backend/app/services/manifest_event_emitter.py:19` |
| `emit_manifest_event` | `function` | ✅ yes | `spikes/HUB-001/backend/app/services/manifest_event_activities.py:12` |
| `execute_step` | `function` | ✅ yes | `spikes/HUB-001/backend/app/services/temporal_activities.py:19` |
| `execute_tool_activity` | `function` | ✅ yes | `spikes/HUB-001/backend/app/services/journey_activities.py:22` |
| `generate_implementation` | `function` | ✅ yes | `spikes/HUB-001/backend/app/services/temporal_activities.py:230` |
| `generate_implementation_plan` | `function` | ✅ yes | `spikes/HUB-001/backend/app/services/mcp_client.py:44` |
| `generate_workflow` | `function` | ✅ yes | `spikes/HUB-001/backend/app/services/mcp_client.py:13` |
| `generate_workflow` | `function` | ✅ yes | `spikes/HUB-001/backend/app/services/temporal_activities.py:204` |
| `get_workflow_result` | `function` | ✅ yes | `spikes/HUB-001/backend/app/services/temporal_client.py:100` |
| `handle_step_error_activity` | `function` | ✅ yes | `spikes/HUB-001/backend/app/services/journey_activities.py:56` |
| `human_approval_signal` | `function` | ✅ yes | `spikes/HUB-001/backend/app/services/journey_workflow.py:32` |
| `run` | `function` | ✅ yes | `spikes/HUB-001/backend/app/services/temporal_workflow.py:22` |
| `run_worker` | `function` | ✅ yes | `spikes/HUB-001/backend/app/services/temporal_worker.py:98` |
| `simulate_execution` | `function` | ✅ yes | `spikes/HUB-001/backend/app/services/mcp_client.py:77` |
| `simulate_execution` | `function` | ✅ yes | `spikes/HUB-001/backend/app/services/temporal_activities.py:265` |
| `start` | `function` | ✅ yes | `spikes/HUB-001/backend/app/services/temporal_worker.py:60` |
| `start_plan_execution` | `function` | ✅ yes | `spikes/HUB-001/backend/app/services/temporal_client.py:48` |
| `stop` | `function` | ✅ yes | `spikes/HUB-001/backend/app/services/temporal_worker.py:89` |
| `wait_for_human_approval_activity` | `function` | ✅ yes | `spikes/HUB-001/backend/app/services/journey_activities.py:38` |

### `spikes/HUB-001/backend/app/templates`

_1 symbol(s); 1 documented (100% (1/1))._

| Symbol | Kind | Has docstring? | Source |
|---|---|---|---|
| `get_data_processing_template` | `function` | ✅ yes | `spikes/HUB-001/backend/app/templates/plan_templates.py:10` |

### `spikes/HUB-002/mcp-client`

_7 symbol(s); 7 documented (100% (7/7))._

| Symbol | Kind | Has docstring? | Source |
|---|---|---|---|
| `call_mcp_tool` | `function` | ✅ yes | `spikes/HUB-002/mcp-client/canvas.py:51` |
| `execute_journey_from_file` | `function` | ✅ yes | `spikes/HUB-002/mcp-client/canvas.py:282` |
| `extract_id_from_response` | `function` | ✅ yes | `spikes/HUB-002/mcp-client/canvas.py:99` |
| `load_journey_manifest` | `function` | ✅ yes | `spikes/HUB-002/mcp-client/canvas.py:32` |
| `main` | `function` | ✅ yes | `spikes/HUB-002/mcp-client/canvas.py:326` |
| `on_progress` | `function` | ✅ yes | `spikes/HUB-002/mcp-client/canvas.py:139` |
| `stream_journey_progress_from_tool` | `function` | ✅ yes | `spikes/HUB-002/mcp-client/canvas.py:118` |

### `spikes/HUB-002/mcp-server`

_21 symbol(s); 16 documented (76% (16/21))._

| Symbol | Kind | Has docstring? | Source |
|---|---|---|---|
| `journey_compile` | `function` | ❌ no | `spikes/HUB-002/mcp-server/server.py:30` |
| `journey_run` | `function` | ❌ no | `spikes/HUB-002/mcp-server/server.py:53` |
| `journey_status` | `function` | ❌ no | `spikes/HUB-002/mcp-server/server.py:206` |
| `validate_status` | `function` | ❌ no | `spikes/HUB-002/mcp-server/schemas.py:54` |
| `validate_steps` | `function` | ❌ no | `spikes/HUB-002/mcp-server/schemas.py:31` |
| `CompileResponse` | `class` | ✅ yes | `spikes/HUB-002/mcp-server/schemas.py:47` |
| `JourneyDefinition` | `class` | ✅ yes | `spikes/HUB-002/mcp-server/schemas.py:24` |
| `JourneyStep` | `class` | ✅ yes | `spikes/HUB-002/mcp-server/schemas.py:15` |
| `ProgressNotification` | `class` | ✅ yes | `spikes/HUB-002/mcp-server/schemas.py:98` |
| `RunResponse` | `class` | ✅ yes | `spikes/HUB-002/mcp-server/schemas.py:70` |
| `RunStatus` | `class` | ✅ yes | `spikes/HUB-002/mcp-server/schemas.py:62` |
| `SessionManager` | `class` | ✅ yes | `spikes/HUB-002/mcp-server/session_manager.py:13` |
| `StatusResponse` | `class` | ✅ yes | `spikes/HUB-002/mcp-server/schemas.py:79` |
| `cleanup_old_runs` | `function` | ✅ yes | `spikes/HUB-002/mcp-server/session_manager.py:139` |
| `create_journey` | `function` | ✅ yes | `spikes/HUB-002/mcp-server/session_manager.py:25` |
| `create_run` | `function` | ✅ yes | `spikes/HUB-002/mcp-server/session_manager.py:37` |
| `get_journey` | `function` | ✅ yes | `spikes/HUB-002/mcp-server/session_manager.py:32` |
| `get_run` | `function` | ✅ yes | `spikes/HUB-002/mcp-server/session_manager.py:69` |
| `get_session_runs` | `function` | ✅ yes | `spikes/HUB-002/mcp-server/session_manager.py:134` |
| `get_status_response` | `function` | ✅ yes | `spikes/HUB-002/mcp-server/session_manager.py:113` |
| `update_run_status` | `function` | ✅ yes | `spikes/HUB-002/mcp-server/session_manager.py:74` |

### `spikes/HUB-002/rest-api`

_7 symbol(s); 7 documented (100% (7/7))._

| Symbol | Kind | Has docstring? | Source |
|---|---|---|---|
| `RunJourneyRequest` | `class` | ✅ yes | `spikes/HUB-002/rest-api/server.py:32` |
| `compile_journey` | `function` | ✅ yes | `spikes/HUB-002/rest-api/server.py:45` |
| `execute_journey_background` | `function` | ✅ yes | `spikes/HUB-002/rest-api/server.py:69` |
| `get_journey_status` | `function` | ✅ yes | `spikes/HUB-002/rest-api/server.py:217` |
| `health_check` | `function` | ✅ yes | `spikes/HUB-002/rest-api/server.py:231` |
| `root` | `function` | ✅ yes | `spikes/HUB-002/rest-api/server.py:237` |
| `run_journey` | `function` | ✅ yes | `spikes/HUB-002/rest-api/server.py:173` |

### `spikes/HUB-003`

_1 symbol(s); 1 documented (100% (1/1))._

| Symbol | Kind | Has docstring? | Source |
|---|---|---|---|
| `main` | `function` | ✅ yes | `spikes/HUB-003/run_tests.py:12` |

### `spikes/HUB-003/compiler`

_31 symbol(s); 31 documented (100% (31/31))._

| Symbol | Kind | Has docstring? | Source |
|---|---|---|---|
| `CompilationError` | `class` | ✅ yes | `spikes/HUB-003/compiler/compiler.py:12` |
| `CompiledJourney` | `class` | ✅ yes | `spikes/HUB-003/compiler/models.py:83` |
| `Edge` | `class` | ✅ yes | `spikes/HUB-003/compiler/models.py:75` |
| `JourneyManifest` | `class` | ✅ yes | `spikes/HUB-003/compiler/models.py:52` |
| `JourneyStep` | `class` | ✅ yes | `spikes/HUB-003/compiler/models.py:38` |
| `StepConditions` | `class` | ✅ yes | `spikes/HUB-003/compiler/models.py:14` |
| `StepHuman` | `class` | ✅ yes | `spikes/HUB-003/compiler/models.py:29` |
| `StepLoop` | `class` | ✅ yes | `spikes/HUB-003/compiler/models.py:21` |
| `StepParams` | `class` | ✅ yes | `spikes/HUB-003/compiler/models.py:9` |
| `ValidationError` | `class` | ✅ yes | `spikes/HUB-003/compiler/validator.py:13` |
| `build_edges` | `function` | ✅ yes | `spikes/HUB-003/compiler/compiler.py:197` |
| `check_entry_step` | `function` | ✅ yes | `spikes/HUB-003/compiler/compiler.py:76` |
| `check_human_step_constraints` | `function` | ✅ yes | `spikes/HUB-003/compiler/compiler.py:124` |
| `check_loop_constraints` | `function` | ✅ yes | `spikes/HUB-003/compiler/compiler.py:94` |
| `check_step_references` | `function` | ✅ yes | `spikes/HUB-003/compiler/compiler.py:34` |
| `check_unique_step_ids` | `function` | ✅ yes | `spikes/HUB-003/compiler/compiler.py:17` |
| `check_unreachable_steps` | `function` | ✅ yes | `spikes/HUB-003/compiler/compiler.py:146` |
| `compile_journey` | `function` | ✅ yes | `spikes/HUB-003/compiler/compiler.py:284` |
| `detect_journey_type` | `function` | ✅ yes | `spikes/HUB-003/compiler/loader.py:29` |
| `determine_entry_step` | `function` | ✅ yes | `spikes/HUB-003/compiler/compiler.py:262` |
| `get_incoming_edges` | `function` | ✅ yes | `spikes/HUB-003/compiler/models.py:103` |
| `get_outgoing_edges` | `function` | ✅ yes | `spikes/HUB-003/compiler/models.py:99` |
| `get_schema_path` | `function` | ✅ yes | `spikes/HUB-003/compiler/loader.py:45` |
| `get_step` | `function` | ✅ yes | `spikes/HUB-003/compiler/models.py:95` |
| `load_and_parse_manifest` | `function` | ✅ yes | `spikes/HUB-003/compiler/loader.py:63` |
| `load_manifest` | `function` | ✅ yes | `spikes/HUB-003/compiler/loader.py:11` |
| `main` | `function` | ✅ yes | `spikes/HUB-003/compiler/cli.py:13` |
| `mark_reachable` | `function` | ✅ yes | `spikes/HUB-003/compiler/compiler.py:159` |
| `validate_manifest` | `function` | ✅ yes | `spikes/HUB-003/compiler/validator.py:18` |
| `validate_manifest_strict` | `function` | ✅ yes | `spikes/HUB-003/compiler/validator.py:81` |
| `validate_steps` | `function` | ✅ yes | `spikes/HUB-003/compiler/models.py:65` |

### `spikes/HUB-003/temporal_executor`

_18 symbol(s); 18 documented (100% (18/18))._

| Symbol | Kind | Has docstring? | Source |
|---|---|---|---|
| `JourneyExecutor` | `class` | ✅ yes | `spikes/HUB-003/temporal_executor/client.py:26` |
| `JourneyWorkflow` | `class` | ✅ yes | `spikes/HUB-003/temporal_executor/workflows.py:31` |
| `TemporalConfig` | `class` | ✅ yes | `spikes/HUB-003/temporal_executor/config.py:9` |
| `connect` | `function` | ✅ yes | `spikes/HUB-003/temporal_executor/client.py:36` |
| `disconnect` | `function` | ✅ yes | `spikes/HUB-003/temporal_executor/client.py:54` |
| `execute_tool_activity` | `function` | ✅ yes | `spikes/HUB-003/temporal_executor/activities.py:15` |
| `from_env` | `function` | ✅ yes | `spikes/HUB-003/temporal_executor/config.py:20` |
| `get_workflow_result` | `function` | ✅ yes | `spikes/HUB-003/temporal_executor/client.py:92` |
| `handle_step_error_activity` | `function` | ✅ yes | `spikes/HUB-003/temporal_executor/activities.py:97` |
| `human_approval_signal` | `function` | ✅ yes | `spikes/HUB-003/temporal_executor/workflows.py:43` |
| `main` | `function` | ✅ yes | `spikes/HUB-003/temporal_executor/example_usage.py:18` |
| `main` | `function` | ✅ yes | `spikes/HUB-003/temporal_executor/run_executor.py:18` |
| `run` | `function` | ✅ yes | `spikes/HUB-003/temporal_executor/workflows.py:105` |
| `run_journey_from_file` | `function` | ✅ yes | `spikes/HUB-003/temporal_executor/client.py:129` |
| `run_workflow` | `function` | ✅ yes | `spikes/HUB-003/temporal_executor/client.py:109` |
| `start_worker` | `function` | ✅ yes | `spikes/HUB-003/temporal_executor/client.py:158` |
| `start_workflow` | `function` | ✅ yes | `spikes/HUB-003/temporal_executor/client.py:60` |
| `wait_for_human_approval_activity` | `function` | ✅ yes | `spikes/HUB-003/temporal_executor/activities.py:53` |

### `spikes/HUB-004`

_1 symbol(s); 1 documented (100% (1/1))._

| Symbol | Kind | Has docstring? | Source |
|---|---|---|---|
| `KafkaConfig` | `class` | ✅ yes | `spikes/HUB-004/config.py:8` |

### `spikes/HUB-004/consumer`

_7 symbol(s); 1 documented (14% (1/7))._

| Symbol | Kind | Has docstring? | Source |
|---|---|---|---|
| `close` | `function` | ❌ no | `spikes/HUB-004/consumer/control_tower_consumer.py:128` |
| `consume` | `function` | ❌ no | `spikes/HUB-004/consumer/control_tower_consumer.py:93` |
| `main` | `function` | ❌ no | `spikes/HUB-004/consumer/control_tower_consumer.py:132` |
| `on_signal` | `function` | ❌ no | `spikes/HUB-004/consumer/control_tower_consumer.py:150` |
| `start` | `function` | ❌ no | `spikes/HUB-004/consumer/control_tower_consumer.py:111` |
| `stop` | `function` | ❌ no | `spikes/HUB-004/consumer/control_tower_consumer.py:123` |
| `ControlTowerConsumer` | `class` | ✅ yes | `spikes/HUB-004/consumer/control_tower_consumer.py:18` |

### `spikes/HUB-004/producer`

_4 symbol(s); 2 documented (50% (2/4))._

| Symbol | Kind | Has docstring? | Source |
|---|---|---|---|
| `close` | `function` | ❌ no | `spikes/HUB-004/producer/kafka_producer.py:191` |
| `get_kafka_producer` | `function` | ❌ no | `spikes/HUB-004/producer/kafka_producer.py:196` |
| `KafkaProducer` | `class` | ✅ yes | `spikes/HUB-004/producer/kafka_producer.py:17` |
| `emit_manifest_event` | `function` | ✅ yes | `spikes/HUB-004/producer/kafka_producer.py:148` |

### `spikes/HUB-006`

_3 symbol(s); 3 documented (100% (3/3))._

| Symbol | Kind | Has docstring? | Source |
|---|---|---|---|
| `print_banner` | `function` | ✅ yes | `spikes/HUB-006/run_tests.py:16` |
| `run_all_tests` | `function` | ✅ yes | `spikes/HUB-006/run_tests.py:24` |
| `run_specific_connector` | `function` | ✅ yes | `spikes/HUB-006/run_tests.py:95` |

### `spikes/HUB-006/audit`

_11 symbol(s); 11 documented (100% (11/11))._

| Symbol | Kind | Has docstring? | Source |
|---|---|---|---|
| `AuditEventType` | `class` | ✅ yes | `spikes/HUB-006/audit/audit_service.py:12` |
| `AuditService` | `class` | ✅ yes | `spikes/HUB-006/audit/audit_service.py:32` |
| `emit` | `function` | ✅ yes | `spikes/HUB-006/audit/audit_service.py:42` |
| `export_to_json` | `function` | ✅ yes | `spikes/HUB-006/audit/audit_service.py:228` |
| `generate_evidence_report` | `function` | ✅ yes | `spikes/HUB-006/audit/audit_service.py:195` |
| `get_events_by_tenant` | `function` | ✅ yes | `spikes/HUB-006/audit/audit_service.py:120` |
| `get_events_by_trace` | `function` | ✅ yes | `spikes/HUB-006/audit/audit_service.py:112` |
| `get_events_by_type` | `function` | ✅ yes | `spikes/HUB-006/audit/audit_service.py:116` |
| `get_statistics` | `function` | ✅ yes | `spikes/HUB-006/audit/audit_service.py:124` |
| `print_audit_trail` | `function` | ✅ yes | `spikes/HUB-006/audit/audit_service.py:133` |
| `verify_audit_completeness` | `function` | ✅ yes | `spikes/HUB-006/audit/audit_service.py:167` |

### `spikes/HUB-006/config`

_14 symbol(s); 14 documented (100% (14/14))._

| Symbol | Kind | Has docstring? | Source |
|---|---|---|---|
| `ConfigManager` | `class` | ✅ yes | `spikes/HUB-006/config/config_manager.py:11` |
| `get_auth_config` | `function` | ✅ yes | `spikes/HUB-006/config/config_manager.py:77` |
| `get_auth_strategy` | `function` | ✅ yes | `spikes/HUB-006/config/config_manager.py:68` |
| `get_connector_config` | `function` | ✅ yes | `spikes/HUB-006/config/config_manager.py:53` |
| `get_filtering_rules` | `function` | ✅ yes | `spikes/HUB-006/config/config_manager.py:82` |
| `get_jwks` | `function` | ✅ yes | `spikes/HUB-006/config/config_manager.py:121` |
| `get_pii_patterns` | `function` | ✅ yes | `spikes/HUB-006/config/config_manager.py:114` |
| `get_private_key` | `function` | ✅ yes | `spikes/HUB-006/config/config_manager.py:125` |
| `get_rate_limits` | `function` | ✅ yes | `spikes/HUB-006/config/config_manager.py:144` |
| `get_request_filters` | `function` | ✅ yes | `spikes/HUB-006/config/config_manager.py:97` |
| `get_response_filters` | `function` | ✅ yes | `spikes/HUB-006/config/config_manager.py:102` |
| `get_sensitive_fields` | `function` | ✅ yes | `spikes/HUB-006/config/config_manager.py:107` |
| `is_operation_allowed` | `function` | ✅ yes | `spikes/HUB-006/config/config_manager.py:135` |
| `list_connectors` | `function` | ✅ yes | `spikes/HUB-006/config/config_manager.py:129` |

### `spikes/HUB-006/connectors`

_6 symbol(s); 6 documented (100% (6/6))._

| Symbol | Kind | Has docstring? | Source |
|---|---|---|---|
| `SalesforceConnector` | `class` | ✅ yes | `spikes/HUB-006/connectors/salesforce_connector.py:13` |
| `ServiceNowConnector` | `class` | ✅ yes | `spikes/HUB-006/connectors/servicenow_connector.py:11` |
| `ZendeskConnector` | `class` | ✅ yes | `spikes/HUB-006/connectors/zendesk_connector.py:11` |
| `invoke` | `function` | ✅ yes | `spikes/HUB-006/connectors/salesforce_connector.py:81` |
| `invoke` | `function` | ✅ yes | `spikes/HUB-006/connectors/servicenow_connector.py:82` |
| `invoke` | `function` | ✅ yes | `spikes/HUB-006/connectors/zendesk_connector.py:133` |

### `spikes/HUB-006/gateway`

_2 symbol(s); 2 documented (100% (2/2))._

| Symbol | Kind | Has docstring? | Source |
|---|---|---|---|
| `ConnectorGateway` | `class` | ✅ yes | `spikes/HUB-006/gateway/connector_gateway.py:13` |
| `invoke_connector` | `function` | ✅ yes | `spikes/HUB-006/gateway/connector_gateway.py:33` |

### `spikes/HUB-006/hub`

_3 symbol(s); 3 documented (100% (3/3))._

| Symbol | Kind | Has docstring? | Source |
|---|---|---|---|
| `IntegrationHub` | `class` | ✅ yes | `spikes/HUB-006/hub/integration_hub.py:13` |
| `create_run` | `function` | ✅ yes | `spikes/HUB-006/hub/integration_hub.py:23` |
| `execute_connector_step` | `function` | ✅ yes | `spikes/HUB-006/hub/integration_hub.py:47` |

### `spikes/HUB-006/policy`

_6 symbol(s); 6 documented (100% (6/6))._

| Symbol | Kind | Has docstring? | Source |
|---|---|---|---|
| `OPAPolicyEngine` | `class` | ✅ yes | `spikes/HUB-006/policy/opa_engine.py:15` |
| `PolicyDecision` | `class` | ✅ yes | `spikes/HUB-006/policy/opa_engine.py:9` |
| `check_policy` | `function` | ✅ yes | `spikes/HUB-006/policy/opa_engine.py:91` |
| `check_residency` | `function` | ✅ yes | `spikes/HUB-006/policy/opa_engine.py:203` |
| `get_tenant_policy` | `function` | ✅ yes | `spikes/HUB-006/policy/opa_engine.py:230` |
| `update_tenant_policy` | `function` | ✅ yes | `spikes/HUB-006/policy/opa_engine.py:234` |

### `spikes/HUB-006/shim`

_11 symbol(s); 11 documented (100% (11/11))._

| Symbol | Kind | Has docstring? | Source |
|---|---|---|---|
| `AuthShim` | `class` | ✅ yes | `spikes/HUB-006/shim/auth_shim.py:362` |
| `AuthStrategyHandler` | `class` | ✅ yes | `spikes/HUB-006/shim/auth_shim.py:200` |
| `ConfigurableResponseFilter` | `class` | ✅ yes | `spikes/HUB-006/shim/auth_shim.py:24` |
| `ThreatLevel` | `class` | ✅ yes | `spikes/HUB-006/shim/threat_validator.py:21` |
| `ThreatValidator` | `class` | ✅ yes | `spikes/HUB-006/shim/threat_validator.py:30` |
| `filter_connector_response` | `function` | ✅ yes | `spikes/HUB-006/shim/auth_shim.py:558` |
| `filter_response` | `function` | ✅ yes | `spikes/HUB-006/shim/auth_shim.py:39` |
| `generate_token` | `function` | ✅ yes | `spikes/HUB-006/shim/auth_shim.py:205` |
| `get_security_metrics` | `function` | ✅ yes | `spikes/HUB-006/shim/threat_validator.py:362` |
| `prepare_connector_request` | `function` | ✅ yes | `spikes/HUB-006/shim/auth_shim.py:376` |
| `validate_request` | `function` | ✅ yes | `spikes/HUB-006/shim/threat_validator.py:76` |

### `spikes/SHARED-001`

_1 symbol(s); 1 documented (100% (1/1))._

| Symbol | Kind | Has docstring? | Source |
|---|---|---|---|
| `run_all_tests` | `function` | ✅ yes | `spikes/SHARED-001/run_all_tests.py:17` |

### `spikes/SHARED-001/api`

_7 symbol(s); 7 documented (100% (7/7))._

| Symbol | Kind | Has docstring? | Source |
|---|---|---|---|
| `TenantDataRequest` | `class` | ✅ yes | `spikes/SHARED-001/api/main.py:22` |
| `TenantDataResponse` | `class` | ✅ yes | `spikes/SHARED-001/api/main.py:28` |
| `get_tenant_data` | `function` | ✅ yes | `spikes/SHARED-001/api/main.py:47` |
| `get_tenant_metadata` | `function` | ✅ yes | `spikes/SHARED-001/api/main.py:115` |
| `get_tenants_in_region` | `function` | ✅ yes | `spikes/SHARED-001/api/main.py:141` |
| `root` | `function` | ✅ yes | `spikes/SHARED-001/api/main.py:37` |
| `test_cross_region_access` | `function` | ✅ yes | `spikes/SHARED-001/api/main.py:170` |

### `spikes/SHARED-001/enforcement`

_3 symbol(s); 3 documented (100% (3/3))._

| Symbol | Kind | Has docstring? | Source |
|---|---|---|---|
| `block_cross_region_access` | `function` | ✅ yes | `spikes/SHARED-001/enforcement/region_enforcement.py:83` |
| `can_access_tenant_data` | `function` | ✅ yes | `spikes/SHARED-001/enforcement/region_enforcement.py:68` |
| `validate_tenant_region` | `function` | ✅ yes | `spikes/SHARED-001/enforcement/region_enforcement.py:9` |

### `spikes/SHARED-001/metadata`

_6 symbol(s); 6 documented (100% (6/6))._

| Symbol | Kind | Has docstring? | Source |
|---|---|---|---|
| `GlobalMetadataStore` | `class` | ✅ yes | `spikes/SHARED-001/metadata/global_metadata.py:8` |
| `get_all_tenants` | `function` | ✅ yes | `spikes/SHARED-001/metadata/global_metadata.py:95` |
| `get_tenant_config` | `function` | ✅ yes | `spikes/SHARED-001/metadata/global_metadata.py:30` |
| `get_tenant_region` | `function` | ✅ yes | `spikes/SHARED-001/metadata/global_metadata.py:51` |
| `tenant_exists` | `function` | ✅ yes | `spikes/SHARED-001/metadata/global_metadata.py:66` |
| `update_tenant_config` | `function` | ✅ yes | `spikes/SHARED-001/metadata/global_metadata.py:78` |

### `spikes/SHARED-001/regions`

_16 symbol(s); 16 documented (100% (16/16))._

| Symbol | Kind | Has docstring? | Source |
|---|---|---|---|
| `APRegion` | `class` | ✅ yes | `spikes/SHARED-001/regions/ap_region.py:8` |
| `EURegion` | `class` | ✅ yes | `spikes/SHARED-001/regions/eu_region.py:8` |
| `USRegion` | `class` | ✅ yes | `spikes/SHARED-001/regions/us_region.py:8` |
| `get_all_tenants` | `function` | ✅ yes | `spikes/SHARED-001/regions/ap_region.py:75` |
| `get_all_tenants` | `function` | ✅ yes | `spikes/SHARED-001/regions/eu_region.py:88` |
| `get_all_tenants` | `function` | ✅ yes | `spikes/SHARED-001/regions/us_region.py:88` |
| `get_region_store` | `function` | ✅ yes | `spikes/SHARED-001/regions/region_factory.py:10` |
| `get_tenant_data` | `function` | ✅ yes | `spikes/SHARED-001/regions/ap_region.py:30` |
| `get_tenant_data` | `function` | ✅ yes | `spikes/SHARED-001/regions/eu_region.py:43` |
| `get_tenant_data` | `function` | ✅ yes | `spikes/SHARED-001/regions/us_region.py:43` |
| `store_tenant_data` | `function` | ✅ yes | `spikes/SHARED-001/regions/ap_region.py:42` |
| `store_tenant_data` | `function` | ✅ yes | `spikes/SHARED-001/regions/eu_region.py:55` |
| `store_tenant_data` | `function` | ✅ yes | `spikes/SHARED-001/regions/us_region.py:55` |
| `tenant_exists` | `function` | ✅ yes | `spikes/SHARED-001/regions/ap_region.py:63` |
| `tenant_exists` | `function` | ✅ yes | `spikes/SHARED-001/regions/eu_region.py:76` |
| `tenant_exists` | `function` | ✅ yes | `spikes/SHARED-001/regions/us_region.py:76` |

### `spikes/SHARED-001/router`

_4 symbol(s); 4 documented (100% (4/4))._

| Symbol | Kind | Has docstring? | Source |
|---|---|---|---|
| `get_all_tenants_for_region` | `function` | ✅ yes | `spikes/SHARED-001/router/region_router.py:80` |
| `get_region_for_tenant` | `function` | ✅ yes | `spikes/SHARED-001/router/region_router.py:8` |
| `is_valid_region` | `function` | ✅ yes | `spikes/SHARED-001/router/region_router.py:67` |
| `route_request` | `function` | ✅ yes | `spikes/SHARED-001/router/region_router.py:25` |

### `spikes/SHARED-002/services/hub`

_3 symbol(s); 1 documented (33% (1/3))._

| Symbol | Kind | Has docstring? | Source |
|---|---|---|---|
| `JourneyRequest` | `class` | ❌ no | `spikes/SHARED-002/services/hub/main.py:14` |
| `health` | `function` | ❌ no | `spikes/SHARED-002/services/hub/main.py:20` |
| `run_journey` | `function` | ✅ yes | `spikes/SHARED-002/services/hub/main.py:25` |

### `spikes/SHARED-002/services/memory`

_4 symbol(s); 0 documented (0% (0/4))._

| Symbol | Kind | Has docstring? | Source |
|---|---|---|---|
| `StoreRequest` | `class` | ❌ no | `spikes/SHARED-002/services/memory/main.py:14` |
| `get_memory` | `function` | ❌ no | `spikes/SHARED-002/services/memory/main.py:34` |
| `health` | `function` | ❌ no | `spikes/SHARED-002/services/memory/main.py:20` |
| `store_memory` | `function` | ❌ no | `spikes/SHARED-002/services/memory/main.py:25` |

### `src/execution_service`

_4 symbol(s); 4 documented (100% (4/4))._

| Symbol | Kind | Has docstring? | Source |
|---|---|---|---|
| `bootstrap_execution_service` | `function` | ✅ yes | `src/execution_service/app.py:61` |
| `get_all_routers` | `function` | ✅ yes | `src/execution_service/app.py:47` |
| `get_shared_temporal_sdk_client` | `function` | ✅ yes | `src/execution_service/app.py:36` |
| `shutdown_execution_service` | `function` | ✅ yes | `src/execution_service/app.py:129` |

### `src/execution_service/core`

_59 symbol(s); 55 documented (93% (55/59))._

| Symbol | Kind | Has docstring? | Source |
|---|---|---|---|
| `count_failed_steps` | `function` | ❌ no | `src/execution_service/core/finalize_execution.py:26` |
| `count_skipped_steps` | `function` | ❌ no | `src/execution_service/core/finalize_execution.py:32` |
| `is_running` | `function` | ❌ no | `src/execution_service/core/worker.py:47` |
| `stop` | `function` | ❌ no | `src/execution_service/core/worker.py:148` |
| `ExecutionServiceTemporalClient` | `class` | ✅ yes | `src/execution_service/core/temporal_client.py:29` |
| `ExecutionServiceWorker` | `class` | ✅ yes | `src/execution_service/core/worker.py:30` |
| `JourneyStoreWorkflow` | `class` | ✅ yes | `src/execution_service/core/journey_store_workflow.py:70` |
| `approve_plan` | `function` | ✅ yes | `src/execution_service/core/journey_store_workflow.py:216` |
| `approve_plan` | `function` | ✅ yes | `src/execution_service/core/temporal_client.py:537` |
| `attach_plan` | `function` | ✅ yes | `src/execution_service/core/journey_store_workflow.py:179` |
| `attach_plan` | `function` | ✅ yes | `src/execution_service/core/temporal_client.py:481` |
| `cancel` | `function` | ✅ yes | `src/execution_service/core/journey_store_workflow.py:305` |
| `cancel_journey` | `function` | ✅ yes | `src/execution_service/core/temporal_client.py:141` |
| `complete_planning` | `function` | ✅ yes | `src/execution_service/core/journey_store_workflow.py:279` |
| `complete_planning` | `function` | ✅ yes | `src/execution_service/core/temporal_client.py:691` |
| `count_successful_steps` | `function` | ✅ yes | `src/execution_service/core/finalize_execution.py:19` |
| `create_journey` | `function` | ✅ yes | `src/execution_service/core/temporal_client.py:69` |
| `finalize_execution_run` | `function` | ✅ yes | `src/execution_service/core/finalize_execution.py:38` |
| `get_all_step_results` | `function` | ✅ yes | `src/execution_service/core/temporal_client.py:217` |
| `get_journey_payload` | `function` | ✅ yes | `src/execution_service/core/temporal_client.py:126` |
| `get_journey_state` | `function` | ✅ yes | `src/execution_service/core/temporal_client.py:111` |
| `get_payload` | `function` | ✅ yes | `src/execution_service/core/journey_store_workflow.py:475` |
| `get_state` | `function` | ✅ yes | `src/execution_service/core/journey_store_workflow.py:485` |
| `get_step_result` | `function` | ✅ yes | `src/execution_service/core/journey_store_workflow.py:510` |
| `get_step_result` | `function` | ✅ yes | `src/execution_service/core/temporal_client.py:171` |
| `journey_id_from_exec_workflow_id` | `function` | ✅ yes | `src/execution_service/core/finalize_execution.py:137` |
| `query_execution_events` | `function` | ✅ yes | `src/execution_service/core/temporal_client.py:352` |
| `query_execution_plan_steps` | `function` | ✅ yes | `src/execution_service/core/temporal_client.py:400` |
| `query_execution_status` | `function` | ✅ yes | `src/execution_service/core/temporal_client.py:368` |
| `query_execution_step_results` | `function` | ✅ yes | `src/execution_service/core/temporal_client.py:384` |
| `query_execution_step_results` | `function` | ✅ yes | `src/execution_service/core/temporal_client.py:613` |
| `reject_for_replan` | `function` | ✅ yes | `src/execution_service/core/journey_store_workflow.py:241` |
| `reject_for_replan` | `function` | ✅ yes | `src/execution_service/core/temporal_client.py:561` |
| `reject_plan` | `function` | ✅ yes | `src/execution_service/core/journey_store_workflow.py:228` |
| `reject_plan` | `function` | ✅ yes | `src/execution_service/core/temporal_client.py:549` |
| `report_step_result` | `function` | ✅ yes | `src/execution_service/core/journey_store_workflow.py:437` |
| `rerun` | `function` | ✅ yes | `src/execution_service/core/journey_store_workflow.py:342` |
| `rerun_journey` | `function` | ✅ yes | `src/execution_service/core/temporal_client.py:715` |
| `revert_to_approved` | `function` | ✅ yes | `src/execution_service/core/journey_store_workflow.py:319` |
| `revert_to_approved` | `function` | ✅ yes | `src/execution_service/core/temporal_client.py:703` |
| `run` | `function` | ✅ yes | `src/execution_service/core/journey_store_workflow.py:114` |
| `send_hitl_tool_response` | `function` | ✅ yes | `src/execution_service/core/temporal_client.py:437` |
| `send_manual_pause` | `function` | ✅ yes | `src/execution_service/core/temporal_client.py:451` |
| `send_manual_resume` | `function` | ✅ yes | `src/execution_service/core/temporal_client.py:465` |
| `send_step_approval` | `function` | ✅ yes | `src/execution_service/core/temporal_client.py:416` |
| `set_execution_workflow_id` | `function` | ✅ yes | `src/execution_service/core/journey_store_workflow.py:312` |
| `set_indicative_context` | `function` | ✅ yes | `src/execution_service/core/journey_store_workflow.py:272` |
| `set_indicative_context` | `function` | ✅ yes | `src/execution_service/core/temporal_client.py:587` |
| `start` | `function` | ✅ yes | `src/execution_service/core/worker.py:51` |
| `start_execution` | `function` | ✅ yes | `src/execution_service/core/temporal_client.py:252` |
| `sync_execution_state` | `function` | ✅ yes | `src/execution_service/core/temporal_client.py:600` |
| `sync_step_results` | `function` | ✅ yes | `src/execution_service/core/temporal_client.py:629` |
| `update_execution_state` | `function` | ✅ yes | `src/execution_service/core/journey_store_workflow.py:411` |
| `update_journey_payload` | `function` | ✅ yes | `src/execution_service/core/temporal_client.py:97` |
| `update_payload` | `function` | ✅ yes | `src/execution_service/core/journey_store_workflow.py:293` |
| `update_step_output` | `function` | ✅ yes | `src/execution_service/core/journey_store_workflow.py:445` |
| `update_step_output` | `function` | ✅ yes | `src/execution_service/core/temporal_client.py:644` |
| `update_thinking_state` | `function` | ✅ yes | `src/execution_service/core/journey_store_workflow.py:260` |
| `update_thinking_state` | `function` | ✅ yes | `src/execution_service/core/temporal_client.py:574` |

### `src/execution_service/executor`

_80 symbol(s); 69 documented (86% (69/80))._

| Symbol | Kind | Has docstring? | Source |
|---|---|---|---|
| `AgentProtocol` | `class` | ❌ no | `src/execution_service/executor/models.py:19` |
| `Config` | `class` | ❌ no | `src/execution_service/executor/models.py:125` |
| `Config` | `class` | ❌ no | `src/execution_service/executor/models.py:282` |
| `Config` | `class` | ❌ no | `src/execution_service/executor/models.py:406` |
| `Config` | `class` | ❌ no | `src/execution_service/executor/models.py:433` |
| `HITLScenario` | `class` | ❌ no | `src/execution_service/executor/hitl_detector.py:36` |
| `get` | `function` | ❌ no | `src/execution_service/executor/activity.py:491` |
| `get_hitl_queue` | `function` | ❌ no | `src/execution_service/executor/step_executor.py:93` |
| `init_poolmanager` | `function` | ❌ no | `src/execution_service/executor/activity.py:69` |
| `proxy_manager_for` | `function` | ❌ no | `src/execution_service/executor/activity.py:73` |
| `run_executor` | `function` | ❌ no | `src/execution_service/executor/execution_orchestrator.py:193` |
| `Activity` | `class` | ✅ yes | `src/execution_service/executor/activity.py:621` |
| `AgentAuthProvider` | `class` | ✅ yes | `src/execution_service/executor/agent_auth_provider.py:28` |
| `DynamicMCPToolMatcher` | `class` | ✅ yes | `src/execution_service/executor/mcp_tool_matcher.py:374` |
| `ExecuteStepActivity` | `class` | ✅ yes | `src/execution_service/executor/activity.py:642` |
| `ExecutionOrchestrator` | `class` | ✅ yes | `src/execution_service/executor/execution_orchestrator.py:40` |
| `ExecutionResult` | `class` | ✅ yes | `src/execution_service/executor/models.py:410` |
| `ExecutionStatus` | `class` | ✅ yes | `src/execution_service/executor/models.py:24` |
| `HITLDecision` | `class` | ✅ yes | `src/execution_service/executor/models.py:325` |
| `HITLDetector` | `class` | ✅ yes | `src/execution_service/executor/hitl_detector.py:202` |
| `HITLStepConfig` | `class` | ✅ yes | `src/execution_service/executor/models.py:306` |
| `HITLToolResponse` | `class` | ✅ yes | `src/execution_service/executor/models.py:341` |
| `MCPToolMatcher` | `class` | ✅ yes | `src/execution_service/executor/mcp_tool_matcher.py:73` |
| `NormalizedPlan` | `class` | ✅ yes | `src/execution_service/executor/models.py:129` |
| `NormalizedStep` | `class` | ✅ yes | `src/execution_service/executor/models.py:64` |
| `PlanNormalizer` | `class` | ✅ yes | `src/execution_service/executor/normalizer.py:32` |
| `PresignedURLFetcher` | `class` | ✅ yes | `src/execution_service/executor/presigned_url_fetcher.py:16` |
| `ResolvedAgent` | `class` | ✅ yes | `src/execution_service/executor/models.py:150` |
| `StepContext` | `class` | ✅ yes | `src/execution_service/executor/models.py:437` |
| `StepEvent` | `class` | ✅ yes | `src/execution_service/executor/models.py:248` |
| `StepEventType` | `class` | ✅ yes | `src/execution_service/executor/models.py:35` |
| `StepExecutor` | `class` | ✅ yes | `src/execution_service/executor/step_executor.py:47` |
| `StepResult` | `class` | ✅ yes | `src/execution_service/executor/models.py:217` |
| `VerboseStorageClient` | `class` | ✅ yes | `src/execution_service/executor/verbose_storage.py:65` |
| `build_tool_arguments` | `function` | ✅ yes | `src/execution_service/executor/mcp_tool_matcher.py:206` |
| `check_approval` | `function` | ✅ yes | `src/execution_service/executor/hitl_detector.py:411` |
| `check_conversational` | `function` | ✅ yes | `src/execution_service/executor/hitl_detector.py:360` |
| `check_file_upload` | `function` | ✅ yes | `src/execution_service/executor/hitl_detector.py:304` |
| `check_list_selection` | `function` | ✅ yes | `src/execution_service/executor/hitl_detector.py:214` |
| `check_missing_input` | `function` | ✅ yes | `src/execution_service/executor/hitl_detector.py:257` |
| `check_tool_failure` | `function` | ✅ yes | `src/execution_service/executor/hitl_detector.py:467` |
| `delete_caller_token` | `function` | ✅ yes | `src/execution_service/executor/caller_token_store.py:120` |
| `detect` | `function` | ✅ yes | `src/execution_service/executor/hitl_detector.py:502` |
| `execute` | `function` | ✅ yes | `src/execution_service/executor/activity.py:629` |
| `execute` | `function` | ✅ yes | `src/execution_service/executor/activity.py:871` |
| `execute` | `function` | ✅ yes | `src/execution_service/executor/step_executor.py:96` |
| `execute_and_stream` | `function` | ✅ yes | `src/execution_service/executor/execution_orchestrator.py:99` |
| `extract_matching_payload` | `function` | ✅ yes | `src/execution_service/executor/execution_orchestrator.py:456` |
| `fetch` | `function` | ✅ yes | `src/execution_service/executor/presigned_url_fetcher.py:97` |
| `fetch_oauth_token_inline` | `function` | ✅ yes | `src/execution_service/executor/marketplace_auth.py:275` |
| `fetch_secret_details` | `function` | ✅ yes | `src/execution_service/executor/marketplace_auth.py:195` |
| `format_step_event_as_sse` | `function` | ✅ yes | `src/execution_service/executor/event_formatter.py:60` |
| `get_auth_provider` | `function` | ✅ yes | `src/execution_service/executor/agent_auth_provider.py:305` |
| `get_caller_token` | `function` | ✅ yes | `src/execution_service/executor/caller_token_store.py:94` |
| `get_contribution_id_from_metadata` | `function` | ✅ yes | `src/execution_service/executor/marketplace_auth.py:101` |
| `get_marketplace_access_token` | `function` | ✅ yes | `src/execution_service/executor/marketplace_auth.py:178` |
| `get_protocol` | `function` | ✅ yes | `src/execution_service/executor/models.py:202` |
| `get_step_by_id` | `function` | ✅ yes | `src/execution_service/executor/models.py:142` |
| `get_verbose_storage` | `function` | ✅ yes | `src/execution_service/executor/verbose_storage.py:189` |
| `has_inline_auth_credentials` | `function` | ✅ yes | `src/execution_service/executor/marketplace_auth.py:109` |
| `invalidate` | `function` | ✅ yes | `src/execution_service/executor/agent_auth_provider.py:296` |
| `is_configured` | `function` | ✅ yes | `src/execution_service/executor/verbose_storage.py:83` |
| `is_market_research_plan` | `function` | ✅ yes | `src/execution_service/executor/mcp_tool_matcher.py:87` |
| `map_auth_type` | `function` | ✅ yes | `src/execution_service/executor/marketplace_auth.py:80` |
| `match_first_step` | `function` | ✅ yes | `src/execution_service/executor/mcp_tool_matcher.py:156` |
| `match_last_step` | `function` | ✅ yes | `src/execution_service/executor/mcp_tool_matcher.py:189` |
| `match_step` | `function` | ✅ yes | `src/execution_service/executor/mcp_tool_matcher.py:145` |
| `match_steps` | `function` | ✅ yes | `src/execution_service/executor/mcp_tool_matcher.py:388` |
| `normalize` | `function` | ✅ yes | `src/execution_service/executor/normalizer.py:48` |
| `on_step_event` | `function` | ✅ yes | `src/execution_service/executor/execution_orchestrator.py:188` |
| `register_hitl_queue` | `function` | ✅ yes | `src/execution_service/executor/step_executor.py:84` |
| `requires_marketplace_credentials` | `function` | ✅ yes | `src/execution_service/executor/marketplace_auth.py:96` |
| `resolve_agent_auth_headers` | `function` | ✅ yes | `src/execution_service/executor/marketplace_auth.py:418` |
| `resolve_agent_auth_token` | `function` | ✅ yes | `src/execution_service/executor/marketplace_auth.py:347` |
| `resolve_auth_headers` | `function` | ✅ yes | `src/execution_service/executor/agent_auth_provider.py:63` |
| `resolve_marketplace_auth_headers` | `function` | ✅ yes | `src/execution_service/executor/marketplace_auth.py:463` |
| `store_caller_token` | `function` | ✅ yes | `src/execution_service/executor/caller_token_store.py:62` |
| `submit_hitl_response` | `function` | ✅ yes | `src/execution_service/executor/execution_orchestrator.py:72` |
| `unregister_hitl_queue` | `function` | ✅ yes | `src/execution_service/executor/step_executor.py:89` |
| `upload_and_presign` | `function` | ✅ yes | `src/execution_service/executor/verbose_storage.py:132` |

### `src/execution_service/executor/temporal`

_63 symbol(s); 60 documented (95% (60/63))._

| Symbol | Kind | Has docstring? | Source |
|---|---|---|---|
| `awaiting_tool_hitl_for` | `function` | ❌ no | `src/execution_service/executor/temporal/hitl_handler.py:295` |
| `awaiting_tool_hitl_for` | `function` | ❌ no | `src/execution_service/executor/temporal/hitl_handler.py:301` |
| `is_running` | `function` | ❌ no | `src/execution_service/executor/temporal/worker.py:62` |
| `EmbeddedTemporalWorker` | `class` | ✅ yes | `src/execution_service/executor/temporal/worker.py:32` |
| `ExecutorTemporalClient` | `class` | ✅ yes | `src/execution_service/executor/temporal/client.py:22` |
| `HITLHandler` | `class` | ✅ yes | `src/execution_service/executor/temporal/hitl_handler.py:29` |
| `JourneyExecutionWorkflow` | `class` | ✅ yes | `src/execution_service/executor/temporal/workflow.py:62` |
| `PlanningWorkflow` | `class` | ✅ yes | `src/execution_service/executor/temporal/planning_workflow.py:38` |
| `TemporalExecutionStreamHelper` | `class` | ✅ yes | `src/execution_service/executor/temporal/stream_helper.py:73` |
| `ToolExecutionHandler` | `class` | ✅ yes | `src/execution_service/executor/temporal/tool_execution_handler.py:57` |
| `approve` | `function` | ✅ yes | `src/execution_service/executor/temporal/planning_workflow.py:162` |
| `attach_plan` | `function` | ✅ yes | `src/execution_service/executor/temporal/planning_workflow.py:119` |
| `build_execution_dag` | `function` | ✅ yes | `src/execution_service/executor/temporal/dag_utils.py:48` |
| `build_tool_hitl_key` | `function` | ✅ yes | `src/execution_service/executor/temporal/hitl_handler.py:41` |
| `classify_step_failure` | `function` | ✅ yes | `src/execution_service/executor/temporal/errors.py:94` |
| `complete` | `function` | ✅ yes | `src/execution_service/executor/temporal/planning_workflow.py:196` |
| `detect_dag_cycle` | `function` | ✅ yes | `src/execution_service/executor/temporal/dag_utils.py:67` |
| `ensure_queue` | `function` | ✅ yes | `src/execution_service/executor/temporal/worker.py:213` |
| `ensure_sequential_deps` | `function` | ✅ yes | `src/execution_service/executor/temporal/dag_utils.py:19` |
| `execute_and_stream` | `function` | ✅ yes | `src/execution_service/executor/temporal/stream_helper.py:108` |
| `execute_step_with_tracking` | `function` | ✅ yes | `src/execution_service/executor/temporal/tool_execution_handler.py:79` |
| `execute_update_live_state` | `function` | ✅ yes | `src/execution_service/executor/temporal/client.py:156` |
| `expand_selection_with_deps` | `function` | ✅ yes | `src/execution_service/executor/temporal/dag_utils.py:97` |
| `finalize_journey_execution` | `function` | ✅ yes | `src/execution_service/executor/temporal/activities.py:179` |
| `get_events` | `function` | ✅ yes | `src/execution_service/executor/temporal/workflow.py:640` |
| `get_execution_payload` | `function` | ✅ yes | `src/execution_service/executor/temporal/planning_workflow.py:241` |
| `get_hitl_config` | `function` | ✅ yes | `src/execution_service/executor/temporal/hitl_handler.py:106` |
| `get_live_state` | `function` | ✅ yes | `src/execution_service/executor/temporal/workflow.py:687` |
| `get_plan_steps` | `function` | ✅ yes | `src/execution_service/executor/temporal/workflow.py:677` |
| `get_result` | `function` | ✅ yes | `src/execution_service/executor/temporal/client.py:265` |
| `get_state` | `function` | ✅ yes | `src/execution_service/executor/temporal/planning_workflow.py:236` |
| `get_status` | `function` | ✅ yes | `src/execution_service/executor/temporal/workflow.py:650` |
| `get_step_results` | `function` | ✅ yes | `src/execution_service/executor/temporal/workflow.py:672` |
| `handle_approval_signal` | `function` | ✅ yes | `src/execution_service/executor/temporal/hitl_handler.py:259` |
| `handle_selection_signal` | `function` | ✅ yes | `src/execution_service/executor/temporal/hitl_handler.py:223` |
| `handle_tool_hitl_signal` | `function` | ✅ yes | `src/execution_service/executor/temporal/hitl_handler.py:350` |
| `hitl_tool_response_signal` | `function` | ✅ yes | `src/execution_service/executor/temporal/workflow.py:557` |
| `is_step_selected` | `function` | ✅ yes | `src/execution_service/executor/temporal/hitl_handler.py:100` |
| `manual_pause_signal` | `function` | ✅ yes | `src/execution_service/executor/temporal/workflow.py:596` |
| `manual_resume_signal` | `function` | ✅ yes | `src/execution_service/executor/temporal/workflow.py:602` |
| `query_events` | `function` | ✅ yes | `src/execution_service/executor/temporal/client.py:112` |
| `query_status` | `function` | ✅ yes | `src/execution_service/executor/temporal/client.py:134` |
| `reject` | `function` | ✅ yes | `src/execution_service/executor/temporal/planning_workflow.py:177` |
| `resolve_and_execute_step` | `function` | ✅ yes | `src/execution_service/executor/temporal/activities.py:216` |
| `resolve_selection` | `function` | ✅ yes | `src/execution_service/executor/temporal/hitl_handler.py:55` |
| `run` | `function` | ✅ yes | `src/execution_service/executor/temporal/planning_workflow.py:74` |
| `run` | `function` | ✅ yes | `src/execution_service/executor/temporal/workflow.py:138` |
| `send_hitl_tool_response` | `function` | ✅ yes | `src/execution_service/executor/temporal/client.py:241` |
| `send_step_approval` | `function` | ✅ yes | `src/execution_service/executor/temporal/client.py:207` |
| `send_step_selection` | `function` | ✅ yes | `src/execution_service/executor/temporal/client.py:184` |
| `start` | `function` | ✅ yes | `src/execution_service/executor/temporal/worker.py:66` |
| `start_execution` | `function` | ✅ yes | `src/execution_service/executor/temporal/client.py:61` |
| `step_approval_signal` | `function` | ✅ yes | `src/execution_service/executor/temporal/workflow.py:552` |
| `step_selection_signal` | `function` | ✅ yes | `src/execution_service/executor/temporal/workflow.py:547` |
| `stop` | `function` | ✅ yes | `src/execution_service/executor/temporal/worker.py:263` |
| `store_payload` | `function` | ✅ yes | `src/execution_service/executor/temporal/planning_workflow.py:151` |
| `throttled_execute` | `function` | ✅ yes | `src/execution_service/executor/temporal/tool_execution_handler.py:580` |
| `tool_result_signal` | `function` | ✅ yes | `src/execution_service/executor/temporal/workflow.py:608` |
| `update_step_output_signal` | `function` | ✅ yes | `src/execution_service/executor/temporal/workflow.py:569` |
| `update_thinking_state` | `function` | ✅ yes | `src/execution_service/executor/temporal/planning_workflow.py:212` |
| `wait_for_selection` | `function` | ✅ yes | `src/execution_service/executor/temporal/hitl_handler.py:140` |
| `wait_for_step_approval` | `function` | ✅ yes | `src/execution_service/executor/temporal/hitl_handler.py:172` |
| `wait_for_tool_hitl` | `function` | ✅ yes | `src/execution_service/executor/temporal/hitl_handler.py:305` |

### `src/execution_service/models`

_12 symbol(s); 12 documented (100% (12/12))._

| Symbol | Kind | Has docstring? | Source |
|---|---|---|---|
| `CancelJourneyResponse` | `class` | ✅ yes | `src/execution_service/models/responses.py:64` |
| `CreateJourneyRequest` | `class` | ✅ yes | `src/execution_service/models/requests.py:10` |
| `CreateJourneyResponse` | `class` | ✅ yes | `src/execution_service/models/responses.py:11` |
| `ExecuteJourneyRequest` | `class` | ✅ yes | `src/execution_service/models/requests.py:47` |
| `JourneyPayloadResponse` | `class` | ✅ yes | `src/execution_service/models/responses.py:41` |
| `JourneyStateResponse` | `class` | ✅ yes | `src/execution_service/models/responses.py:26` |
| `SendInputResponse` | `class` | ✅ yes | `src/execution_service/models/responses.py:72` |
| `SendJourneyInputRequest` | `class` | ✅ yes | `src/execution_service/models/requests.py:75` |
| `StepResultResponse` | `class` | ✅ yes | `src/execution_service/models/responses.py:50` |
| `UpdateJourneyRequest` | `class` | ✅ yes | `src/execution_service/models/requests.py:30` |
| `UpdateJourneyResponse` | `class` | ✅ yes | `src/execution_service/models/responses.py:19` |
| `UpdateStepOutputRequest` | `class` | ✅ yes | `src/execution_service/models/requests.py:93` |

### `src/execution_service/repositories`

_13 symbol(s); 13 documented (100% (13/13))._

| Symbol | Kind | Has docstring? | Source |
|---|---|---|---|
| `AgentRegistryRepository` | `class` | ✅ yes | `src/execution_service/repositories/agent_registry_repository.py:82` |
| `activate_agent` | `function` | ✅ yes | `src/execution_service/repositories/agent_registry_repository.py:608` |
| `close` | `function` | ✅ yes | `src/execution_service/repositories/agent_registry_repository.py:620` |
| `create_agent` | `function` | ✅ yes | `src/execution_service/repositories/agent_registry_repository.py:410` |
| `deactivate_agent` | `function` | ✅ yes | `src/execution_service/repositories/agent_registry_repository.py:596` |
| `delete_agent` | `function` | ✅ yes | `src/execution_service/repositories/agent_registry_repository.py:541` |
| `get_agent_by_id` | `function` | ✅ yes | `src/execution_service/repositories/agent_registry_repository.py:122` |
| `get_agents_by_provider` | `function` | ✅ yes | `src/execution_service/repositories/agent_registry_repository.py:326` |
| `get_agents_by_tags` | `function` | ✅ yes | `src/execution_service/repositories/agent_registry_repository.py:367` |
| `get_agents_by_tenant` | `function` | ✅ yes | `src/execution_service/repositories/agent_registry_repository.py:170` |
| `get_agents_by_type` | `function` | ✅ yes | `src/execution_service/repositories/agent_registry_repository.py:285` |
| `get_all_agents` | `function` | ✅ yes | `src/execution_service/repositories/agent_registry_repository.py:235` |
| `update_agent` | `function` | ✅ yes | `src/execution_service/repositories/agent_registry_repository.py:475` |

### `src/execution_service/routers`

_23 symbol(s); 19 documented (82% (19/23))._

| Symbol | Kind | Has docstring? | Source |
|---|---|---|---|
| `get_step_result` | `function` | ❌ no | `src/execution_service/routers/steps.py:20` |
| `set_execution_client` | `function` | ❌ no | `src/execution_service/routers/execute.py:37` |
| `set_journey_store_service` | `function` | ❌ no | `src/execution_service/routers/journeys.py:51` |
| `update_step_output` | `function` | ❌ no | `src/execution_service/routers/steps.py:65` |
| `approve_plan` | `function` | ✅ yes | `src/execution_service/routers/planning.py:74` |
| `attach_plan` | `function` | ✅ yes | `src/execution_service/routers/planning.py:31` |
| `cancel_journey` | `function` | ✅ yes | `src/execution_service/routers/journeys.py:227` |
| `complete_planning` | `function` | ✅ yes | `src/execution_service/routers/planning.py:305` |
| `create_journey` | `function` | ✅ yes | `src/execution_service/routers/journeys.py:59` |
| `event_stream` | `function` | ✅ yes | `src/execution_service/routers/execute.py:303` |
| `event_stream` | `function` | ✅ yes | `src/execution_service/routers/stream.py:68` |
| `execute_journey_stream` | `function` | ✅ yes | `src/execution_service/routers/execute.py:178` |
| `get_journey_payload` | `function` | ✅ yes | `src/execution_service/routers/journeys.py:132` |
| `get_journey_state` | `function` | ✅ yes | `src/execution_service/routers/journeys.py:100` |
| `get_workflow_context` | `function` | ✅ yes | `src/execution_service/routers/context.py:94` |
| `health_check` | `function` | ✅ yes | `src/execution_service/routers/health.py:10` |
| `reject_for_replan` | `function` | ✅ yes | `src/execution_service/routers/planning.py:169` |
| `reject_plan` | `function` | ✅ yes | `src/execution_service/routers/planning.py:134` |
| `send_journey_input` | `function` | ✅ yes | `src/execution_service/routers/input.py:24` |
| `set_indicative_context` | `function` | ✅ yes | `src/execution_service/routers/planning.py:262` |
| `stream_journey_events` | `function` | ✅ yes | `src/execution_service/routers/stream.py:26` |
| `update_journey` | `function` | ✅ yes | `src/execution_service/routers/journeys.py:164` |
| `update_thinking_state` | `function` | ✅ yes | `src/execution_service/routers/planning.py:215` |

### `src/execution_service/services`

_13 symbol(s); 13 documented (100% (13/13))._

| Symbol | Kind | Has docstring? | Source |
|---|---|---|---|
| `JourneyStoreService` | `class` | ✅ yes | `src/execution_service/services/journey_store.py:17` |
| `cancel_journey` | `function` | ✅ yes | `src/execution_service/services/journey_store.py:76` |
| `create_journey` | `function` | ✅ yes | `src/execution_service/services/journey_store.py:27` |
| `get_all_step_results` | `function` | ✅ yes | `src/execution_service/services/journey_store.py:104` |
| `get_execution_plan_steps` | `function` | ✅ yes | `src/execution_service/services/journey_store.py:127` |
| `get_execution_status` | `function` | ✅ yes | `src/execution_service/services/journey_store.py:115` |
| `get_execution_step_results` | `function` | ✅ yes | `src/execution_service/services/journey_store.py:120` |
| `get_journey_payload` | `function` | ✅ yes | `src/execution_service/services/journey_store.py:65` |
| `get_journey_state` | `function` | ✅ yes | `src/execution_service/services/journey_store.py:54` |
| `get_step_result` | `function` | ✅ yes | `src/execution_service/services/journey_store.py:134` |
| `rerun_journey` | `function` | ✅ yes | `src/execution_service/services/journey_store.py:88` |
| `update_journey` | `function` | ✅ yes | `src/execution_service/services/journey_store.py:40` |
| `update_step_output` | `function` | ✅ yes | `src/execution_service/services/journey_store.py:147` |

### `src/execution_service/utils`

_4 symbol(s); 4 documented (100% (4/4))._

| Symbol | Kind | Has docstring? | Source |
|---|---|---|---|
| `validate_product_caller` | `function` | ✅ yes | `src/execution_service/utils/validation.py:61` |
| `validate_trace_id` | `function` | ✅ yes | `src/execution_service/utils/validation.py:25` |
| `validate_transaction_id` | `function` | ✅ yes | `src/execution_service/utils/validation.py:43` |
| `validated_optional_headers` | `function` | ✅ yes | `src/execution_service/utils/validation.py:90` |

### `src/reinvention_ai_integration_hub`

_4 symbol(s); 4 documented (100% (4/4))._

| Symbol | Kind | Has docstring? | Source |
|---|---|---|---|
| `http_exception_handler` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/app.py:200` |
| `shutdown_event` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/app.py:162` |
| `startup_event` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/app.py:139` |
| `unhandled_exception_handler` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/app.py:225` |

### `src/reinvention_ai_integration_hub/agent_matching`

_11 symbol(s); 11 documented (100% (11/11))._

| Symbol | Kind | Has docstring? | Source |
|---|---|---|---|
| `HybridAgentMatcher` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/agent_matching/hybrid_agent_matcher.py:49` |
| `HybridAgentMatcherError` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/agent_matching/agent_matching_models.py:121` |
| `HybridAgentMatcherResult` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/agent_matching/agent_matching_models.py:125` |
| `RankedAgent` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/agent_matching/agent_matching_models.py:98` |
| `SingleShotAgentMatcher` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/agent_matching/single_shot_agent_matcher.py:74` |
| `SingleShotAgentMatcherError` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/agent_matching/single_shot_agent_matcher.py:65` |
| `StepAgentMatch` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/agent_matching/agent_matching_models.py:107` |
| `WorkflowStep` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/agent_matching/agent_matching_models.py:31` |
| `from_dict` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/agent_matching/agent_matching_models.py:46` |
| `plan` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/agent_matching/hybrid_agent_matcher.py:386` |
| `plan` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/agent_matching/single_shot_agent_matcher.py:790` |

### `src/reinvention_ai_integration_hub/agent_matching/a2a`

_50 symbol(s); 44 documented (88% (44/50))._

| Symbol | Kind | Has docstring? | Source |
|---|---|---|---|
| `discover_agents` | `function` | ❌ no | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:356` |
| `get_agent_card_by_id` | `function` | ❌ no | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:395` |
| `get_agent_card_litellm` | `function` | ❌ no | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:325` |
| `get_agent_skills` | `function` | ❌ no | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:415` |
| `get_well_known_agent_card` | `function` | ❌ no | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:296` |
| `match_agents_by_skills` | `function` | ❌ no | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:450` |
| `A2AClientAgent` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_client_agent.py:201` |
| `A2AClientAgentError` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_client_agent.py:189` |
| `A2ASDKAdapter` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_sdk_adapter.py:55` |
| `AgentCardService` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:46` |
| `AgentMatch` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_client_agent.py:120` |
| `DelegatedTask` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_client_agent.py:136` |
| `SkillMatchRequest` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:435` |
| `SkillMatchResult` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:443` |
| `TaskDelegationError` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_client_agent.py:195` |
| `TaskPriority` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_client_agent.py:67` |
| `TaskRequirements` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_client_agent.py:76` |
| `build_agent_card` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:52` |
| `cancel_task` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_client_agent.py:567` |
| `delegate_task` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_client_agent.py:383` |
| `discover_agents` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_client_agent.py:344` |
| `discover_agents` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:217` |
| `discover_agents_by_skill` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_client_agent.py:362` |
| `execute_task` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_client_agent.py:447` |
| `from_sdk_agent_card` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_sdk_adapter.py:259` |
| `from_sdk_agent_cards` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_sdk_adapter.py:323` |
| `from_sdk_capabilities` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_sdk_adapter.py:155` |
| `from_sdk_provider` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_sdk_adapter.py:197` |
| `from_sdk_skill` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_sdk_adapter.py:110` |
| `get_a2a_client_agent` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_client_agent.py:617` |
| `get_agent_card` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:169` |
| `get_agent_card_service` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:283` |
| `get_all_agent_cards` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:176` |
| `get_all_sdk_agent_cards` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:203` |
| `get_all_tasks` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_client_agent.py:550` |
| `get_sdk_adapter` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_sdk_adapter.py:342` |
| `get_sdk_agent_card` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:184` |
| `get_task` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_client_agent.py:546` |
| `is_sdk_available` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_client_agent.py:271` |
| `is_sdk_available` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_sdk_adapter.py:78` |
| `on_task_completed` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_client_agent.py:605` |
| `on_task_created` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_client_agent.py:597` |
| `on_task_updated` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_client_agent.py:601` |
| `record_state_transition` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_client_agent.py:170` |
| `resolve_remote_agent_card` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_client_agent.py:276` |
| `to_sdk_agent_card` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_sdk_adapter.py:221` |
| `to_sdk_agent_cards` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_sdk_adapter.py:302` |
| `to_sdk_capabilities` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_sdk_adapter.py:134` |
| `to_sdk_provider` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_sdk_adapter.py:177` |
| `to_sdk_skill` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_sdk_adapter.py:87` |

### `src/reinvention_ai_integration_hub/auth`

_8 symbol(s); 6 documented (75% (6/8))._

| Symbol | Kind | Has docstring? | Source |
|---|---|---|---|
| `AuthShimMiddleware` | `class` | ❌ no | `src/reinvention_ai_integration_hub/auth/fastapi_adapter.py:40` |
| `dispatch` | `function` | ❌ no | `src/reinvention_ai_integration_hub/auth/fastapi_adapter.py:45` |
| `TokenClaims` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/auth/dependency.py:57` |
| `check_decision` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/auth/keycloak.py:401` |
| `exchange_token` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/auth/keycloak.py:244` |
| `get_token_claims` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/auth/dependency.py:126` |
| `resolve_em_token` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/auth/keycloak.py:362` |
| `validate_token` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/auth/keycloak.py:148` |

### `src/reinvention_ai_integration_hub/core`

_64 symbol(s); 48 documented (75% (48/64))._

| Symbol | Kind | Has docstring? | Source |
|---|---|---|---|
| `awaiting_review_started` | `function` | ❌ no | `src/reinvention_ai_integration_hub/core/planning_orchestrator.py:234` |
| `executing_completed` | `function` | ❌ no | `src/reinvention_ai_integration_hub/core/planning_orchestrator.py:303` |
| `executing_started` | `function` | ❌ no | `src/reinvention_ai_integration_hub/core/planning_orchestrator.py:258` |
| `executing_step_completed` | `function` | ❌ no | `src/reinvention_ai_integration_hub/core/planning_orchestrator.py:287` |
| `executing_step_started` | `function` | ❌ no | `src/reinvention_ai_integration_hub/core/planning_orchestrator.py:271` |
| `journey_complete` | `function` | ❌ no | `src/reinvention_ai_integration_hub/core/planning_orchestrator.py:318` |
| `plan_approved` | `function` | ❌ no | `src/reinvention_ai_integration_hub/core/planning_orchestrator.py:246` |
| `planning_completed` | `function` | ❌ no | `src/reinvention_ai_integration_hub/core/planning_orchestrator.py:213` |
| `planning_in_progress` | `function` | ❌ no | `src/reinvention_ai_integration_hub/core/planning_orchestrator.py:195` |
| `planning_started` | `function` | ❌ no | `src/reinvention_ai_integration_hub/core/planning_orchestrator.py:185` |
| `replace_bare_json` | `function` | ❌ no | `src/reinvention_ai_integration_hub/core/mcp_connector.py:179` |
| `replace_json_block` | `function` | ❌ no | `src/reinvention_ai_integration_hub/core/mcp_connector.py:170` |
| `set_workflow_id` | `function` | ❌ no | `src/reinvention_ai_integration_hub/core/planning_orchestrator.py:148` |
| `thinking_completed` | `function` | ❌ no | `src/reinvention_ai_integration_hub/core/planning_orchestrator.py:173` |
| `thinking_in_progress` | `function` | ❌ no | `src/reinvention_ai_integration_hub/core/planning_orchestrator.py:163` |
| `thinking_started` | `function` | ❌ no | `src/reinvention_ai_integration_hub/core/planning_orchestrator.py:153` |
| `A2ACaller` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/core/a2a_caller.py:340` |
| `A2ACallerError` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/core/a2a_caller.py:67` |
| `A2ACardResolutionError` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/core/a2a_caller.py:71` |
| `A2AJsonRpcError` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/core/a2a_caller.py:79` |
| `A2ASkillNotFoundError` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/core/a2a_caller.py:75` |
| `AgentActivityEmitter` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/core/planning_orchestrator.py:119` |
| `AgenticOrchestrator` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/core/agentic_orchestrator.py:50` |
| `InvalidTransitionError` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/core/workflow_state_machine.py:54` |
| `MCPConnector` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/core/mcp_connector.py:208` |
| `MCPExecutor` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/core/mcp_executor.py:31` |
| `PlanValidator` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/core/plan_validator.py:33` |
| `PlanningFailedError` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/core/planning_orchestrator.py:65` |
| `SkillsLoader` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/core/skills_loader.py:36` |
| `ToolCallHandler` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/core/tool_call_handler.py:36` |
| `WorkflowStateMachine` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/core/workflow_state_machine.py:72` |
| `allowed_events` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/core/workflow_state_machine.py:114` |
| `build_agent_activity_event` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/core/planning_orchestrator.py:79` |
| `build_message_params` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/core/a2a_caller.py:235` |
| `build_task_params` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/core/a2a_caller.py:293` |
| `call` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/core/mcp_executor.py:258` |
| `call_a2a_jsonrpc` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/core/a2a_caller.py:144` |
| `call_rpc` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/core/a2a_caller.py:372` |
| `can_transition` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/core/workflow_state_machine.py:110` |
| `chat_completion` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/core/mcp_connector.py:823` |
| `chat_completion_stream` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/core/mcp_connector.py:1117` |
| `create_decision_response` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/core/tool_call_handler.py:83` |
| `discover` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/core/a2a_caller.py:368` |
| `execute` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/core/mcp_executor.py:117` |
| `execute_batch` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/core/mcp_executor.py:266` |
| `execute_tools` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/core/tool_call_handler.py:62` |
| `fetch_agent_card` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/core/a2a_caller.py:94` |
| `format_sse` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/core/planning_orchestrator.py:109` |
| `generate_tool_description` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/core/tool_call_handler.py:123` |
| `get_all_skills_combined` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/core/skills_loader.py:294` |
| `get_available_skills` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/core/skills_loader.py:178` |
| `get_combined_skills` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/core/skills_loader.py:188` |
| `get_discovery_system_prompt` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/core/skills_loader.py:237` |
| `get_journey_builder_prompt` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/core/skills_loader.py:277` |
| `get_skill_set` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/core/skills_loader.py:26` |
| `get_skills_loader` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/core/skills_loader.py:224` |
| `get_tool_server_map` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/core/mcp_connector.py:200` |
| `get_tools_requiring_approval` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/core/tool_call_handler.py:47` |
| `load_all_skills` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/core/skills_loader.py:144` |
| `load_skill` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/core/skills_loader.py:159` |
| `run` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/core/agentic_orchestrator.py:127` |
| `send_message` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/core/a2a_caller.py:387` |
| `transition` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/core/workflow_state_machine.py:78` |
| `validate` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/core/plan_validator.py:50` |

### `src/reinvention_ai_integration_hub/executor`

_8 symbol(s); 8 documented (100% (8/8))._

| Symbol | Kind | Has docstring? | Source |
|---|---|---|---|
| `DynamicMCPToolMatcher` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/executor/mcp_tool_matcher.py:347` |
| `MCPToolMatcher` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/executor/mcp_tool_matcher.py:56` |
| `build_tool_arguments` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/executor/mcp_tool_matcher.py:189` |
| `is_market_research_plan` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/executor/mcp_tool_matcher.py:70` |
| `match_first_step` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/executor/mcp_tool_matcher.py:139` |
| `match_last_step` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/executor/mcp_tool_matcher.py:172` |
| `match_step` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/executor/mcp_tool_matcher.py:128` |
| `match_steps` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/executor/mcp_tool_matcher.py:361` |

### `src/reinvention_ai_integration_hub/helpers`

_78 symbol(s); 78 documented (100% (78/78))._

| Symbol | Kind | Has docstring? | Source |
|---|---|---|---|
| `ClaudeSkillLoader` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/helpers/claude_skill_loader.py:169` |
| `EventBuilder` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/helpers/event_builder.py:56` |
| `EventMapper` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/helpers/event_builder.py:451` |
| `JourneyContextTracker` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/helpers/journey_context_tracker.py:14` |
| `JourneyEventType` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/helpers/event_builder.py:13` |
| `MarketplaceInfoPopulator` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/helpers/populate_marketplace_info.py:50` |
| `MetadataBuilder` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/helpers/metadata_builder.py:28` |
| `MetadataContext` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/helpers/metadata_builder.py:12` |
| `ResponseFormat` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/helpers/stream_response_builder.py:114` |
| `StepEventType` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/helpers/event_builder.py:25` |
| `StreamContext` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/helpers/stream_response_builder.py:122` |
| `StreamResponseBuilder` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/helpers/stream_response_builder.py:166` |
| `TaskResponse` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/helpers/event_builder.py:48` |
| `TaskType` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/helpers/event_builder.py:40` |
| `add_custom_metadata` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/helpers/stream_response_builder.py:236` |
| `buffer_content_event` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/helpers/stream_response_builder.py:1150` |
| `build` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/helpers/metadata_builder.py:197` |
| `build_conversation_title_event` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/helpers/stream_response_builder.py:360` |
| `build_error_event` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/helpers/stream_response_builder.py:472` |
| `build_journey_detected_event` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/helpers/stream_response_builder.py:334` |
| `build_metadata` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/helpers/metadata_builder.py:338` |
| `build_stream_end_event` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/helpers/stream_response_builder.py:287` |
| `build_stream_start_event` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/helpers/stream_response_builder.py:272` |
| `clear_cache` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/helpers/claude_skill_loader.py:340` |
| `create_base_metadata` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/helpers/metadata_builder.py:221` |
| `create_execution_metadata` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/helpers/metadata_builder.py:298` |
| `create_journey_event` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/helpers/event_builder.py:87` |
| `create_journey_event` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/helpers/event_builder.py:543` |
| `create_step_event` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/helpers/event_builder.py:151` |
| `create_step_event` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/helpers/event_builder.py:548` |
| `create_stream_end_event` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/helpers/event_builder.py:315` |
| `create_stream_end_event` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/helpers/event_builder.py:555` |
| `create_stream_start_event` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/helpers/event_builder.py:244` |
| `create_streaming_metadata` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/helpers/metadata_builder.py:254` |
| `determine_journey_status` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/helpers/event_builder.py:518` |
| `determine_task_response` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/helpers/event_builder.py:498` |
| `determine_task_type` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/helpers/event_builder.py:478` |
| `enrich_chunk` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/helpers/stream_response_builder.py:949` |
| `ensure_marketplace_info_column` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/helpers/populate_marketplace_info.py:237` |
| `extract_marketplace_info` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/helpers/populate_marketplace_info.py:110` |
| `find_agent_in_db` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/helpers/populate_marketplace_info.py:149` |
| `flush_content_buffer` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/helpers/stream_response_builder.py:1196` |
| `for_agentic` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/helpers/metadata_builder.py:168` |
| `for_execution` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/helpers/metadata_builder.py:139` |
| `for_streaming` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/helpers/metadata_builder.py:110` |
| `format_as_sse` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/helpers/event_builder.py:435` |
| `format_for_client` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/helpers/stream_response_builder.py:731` |
| `format_sse_done` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/helpers/stream_response_builder.py:1230` |
| `format_sse_event` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/helpers/stream_response_builder.py:1223` |
| `get_current_step_from_conversation` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/helpers/journey_context_tracker.py:46` |
| `get_full_content` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/helpers/stream_response_builder.py:356` |
| `get_journey_content` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/helpers/stream_response_builder.py:453` |
| `get_pending_thinking_summary` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/helpers/stream_response_builder.py:437` |
| `get_resolved_model` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/helpers/stream_response_builder.py:240` |
| `get_session_id` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/helpers/stream_response_builder.py:1310` |
| `get_skill_set` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/helpers/claude_skill_loader.py:378` |
| `get_stats` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/helpers/stream_response_builder.py:1314` |
| `get_summary` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/helpers/populate_marketplace_info.py:369` |
| `has_journey` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/helpers/stream_response_builder.py:457` |
| `has_journey_approach_cta` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/helpers/stream_response_builder.py:461` |
| `list_available_skills` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/helpers/claude_skill_loader.py:347` |
| `list_available_subskills` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/helpers/claude_skill_loader.py:317` |
| `load_ask_mode_skill` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/helpers/claude_skill_loader.py:434` |
| `load_journey_builder_skill` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/helpers/claude_skill_loader.py:389` |
| `load_marketplace_data` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/helpers/populate_marketplace_info.py:69` |
| `load_skill` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/helpers/claude_skill_loader.py:176` |
| `load_subskill` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/helpers/claude_skill_loader.py:249` |
| `main` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/helpers/populate_marketplace_info.py:396` |
| `map_executor_status_to_step_event` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/helpers/event_builder.py:457` |
| `match_agent_id` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/helpers/populate_marketplace_info.py:94` |
| `parse_front_matter` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/helpers/claude_skill_loader.py:117` |
| `populate` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/helpers/populate_marketplace_info.py:293` |
| `summarize_thinking` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/helpers/stream_response_builder.py:47` |
| `update_agent_marketplace_info` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/helpers/populate_marketplace_info.py:176` |
| `with_field` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/helpers/metadata_builder.py:83` |
| `with_fields` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/helpers/metadata_builder.py:97` |
| `wrap_stream` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/helpers/stream_response_builder.py:1235` |
| `wrap_stream_with_context_tracking` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/helpers/stream_response_builder.py:961` |

### `src/reinvention_ai_integration_hub/models`

_106 symbol(s); 93 documented (87% (93/106))._

| Symbol | Kind | Has docstring? | Source |
|---|---|---|---|
| `AccuracyResult` | `class` | ❌ no | `src/reinvention_ai_integration_hub/models/evaluation.py:27` |
| `Config` | `class` | ❌ no | `src/reinvention_ai_integration_hub/models/a2a_protocol.py:79` |
| `Config` | `class` | ❌ no | `src/reinvention_ai_integration_hub/models/a2a_protocol.py:290` |
| `Config` | `class` | ❌ no | `src/reinvention_ai_integration_hub/models/agent_registry.py:187` |
| `Config` | `class` | ❌ no | `src/reinvention_ai_integration_hub/models/agent_registry.py:246` |
| `Config` | `class` | ❌ no | `src/reinvention_ai_integration_hub/models/agent_registry.py:294` |
| `Config` | `class` | ❌ no | `src/reinvention_ai_integration_hub/models/tenant_config.py:283` |
| `CreateWorkflowRequest` | `class` | ❌ no | `src/reinvention_ai_integration_hub/models/planning.py:151` |
| `EvaluationPhase` | `class` | ❌ no | `src/reinvention_ai_integration_hub/models/evaluation.py:10` |
| `EvaluationResult` | `class` | ❌ no | `src/reinvention_ai_integration_hub/models/evaluation.py:33` |
| `EvaluationStatus` | `class` | ❌ no | `src/reinvention_ai_integration_hub/models/evaluation.py:15` |
| `FaithfulnessResult` | `class` | ❌ no | `src/reinvention_ai_integration_hub/models/evaluation.py:21` |
| `ValidationSeverity` | `class` | ❌ no | `src/reinvention_ai_integration_hub/models/planning.py:44` |
| `A2AAgentCapabilities` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/models/a2a_protocol.py:139` |
| `A2AAgentCard` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/models/a2a_protocol.py:204` |
| `A2AAgentProvider` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/models/a2a_protocol.py:88` |
| `A2AAgentSkill` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/models/a2a_protocol.py:99` |
| `A2ATask` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/models/a2a_protocol.py:343` |
| `AgentCapabilities` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/models/agent_registry.py:62` |
| `AgentCard` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/models/agent_registry.py:74` |
| `AgentCardSignature` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/models/a2a_protocol.py:192` |
| `AgentDiscoveryQuery` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/models/a2a_protocol.py:431` |
| `AgentDiscoveryResult` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/models/a2a_protocol.py:444` |
| `AgentProtocol` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/models/agent_registry.py:31` |
| `AgentProvider` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/models/agent_registry.py:20` |
| `AgentRegistry` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/models/agent_registry.py:109` |
| `AgentRegistryCreate` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/models/agent_registry.py:192` |
| `AgentRegistryUpdate` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/models/agent_registry.py:250` |
| `AgentSkill` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/models/agent_registry.py:54` |
| `AgentType` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/models/agent_registry.py:12` |
| `AgentUploadResponse` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/models/agent_registry.py:298` |
| `AgenticMetadata` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/models/chat_completion.py:40` |
| `AgenticState` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/models/chat_completion.py:15` |
| `AskModeConfig` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/models/tenant_config.py:9` |
| `AskModeResult` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/models/context_builder.py:577` |
| `AuthLocation` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/models/a2a_protocol.py:48` |
| `AuthType` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/models/agent_registry.py:45` |
| `CancelTaskRequest` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/models/a2a_protocol.py:413` |
| `CancelTaskResponse` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/models/a2a_protocol.py:419` |
| `ChatCompletionChoice` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/models/chat_completion.py:329` |
| `ChatCompletionRequest` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/models/chat_completion.py:201` |
| `ChatCompletionResponse` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/models/chat_completion.py:345` |
| `ChatCompletionUsage` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/models/chat_completion.py:337` |
| `ChatContext` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/models/context_builder.py:533` |
| `ChatMessage` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/models/chat_completion.py:107` |
| `ContextBuildResult` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/models/context_builder.py:565` |
| `ContextBuilderConfig` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/models/context_builder.py:248` |
| `ContextSourceConfig` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/models/context_builder.py:122` |
| `ConversationSummary` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/models/chat_completion.py:160` |
| `ConversationSummaryPrompt` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/models/chat_completion.py:153` |
| `DocumentReference` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/models/chat_completion.py:140` |
| `EnterpriseMemorySourceConfig` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/models/context_builder.py:65` |
| `ExecuteRequest` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/models/execute_request.py:10` |
| `GetTaskRequest` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/models/a2a_protocol.py:403` |
| `GetTaskResponse` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/models/a2a_protocol.py:408` |
| `JourneyPhase` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/models/context_builder.py:24` |
| `LlmCacheConfig` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/models/tenant_config.py:66` |
| `MCPProviderFields` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/models/chat_completion.py:93` |
| `MCPToolCallResult` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/models/chat_completion.py:83` |
| `ManifestType` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/models/agent_registry.py:38` |
| `Plan` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/models/planning.py:97` |
| `PlanPhase` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/models/planning.py:88` |
| `PlanStep` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/models/planning.py:64` |
| `PlanSubPhase` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/models/planning.py:80` |
| `ProjectContext` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/models/context_builder.py:364` |
| `ProjectContextConfig` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/models/context_builder.py:229` |
| `ProjectDocument` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/models/context_builder.py:355` |
| `ProtocolBinding` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/models/a2a_protocol.py:22` |
| `RetrievalStrategy` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/models/context_builder.py:43` |
| `RetrievalTriggers` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/models/context_builder.py:192` |
| `RetrievedContext` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/models/context_builder.py:546` |
| `RuntimeConfig` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/models/agent_registry.py:91` |
| `SecurityScheme` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/models/a2a_protocol.py:60` |
| `SecuritySchemeType` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/models/a2a_protocol.py:39` |
| `SendMessageRequest` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/models/a2a_protocol.py:391` |
| `SendMessageResponse` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/models/a2a_protocol.py:398` |
| `SupportedInterface` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/models/a2a_protocol.py:171` |
| `TaskArtifact` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/models/a2a_protocol.py:326` |
| `TaskMessage` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/models/a2a_protocol.py:335` |
| `TaskState` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/models/a2a_protocol.py:29` |
| `TenantConfig` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/models/tenant_config.py:144` |
| `ToolCall` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/models/chat_completion.py:75` |
| `ToolOption` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/models/chat_completion.py:25` |
| `ValidationResult` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/models/planning.py:55` |
| `Workflow` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/models/planning.py:120` |
| `WorkflowAskModeConfig` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/models/tenant_config.py:29` |
| `WorkflowResponse` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/models/planning.py:155` |
| `WorkflowState` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/models/planning.py:26` |
| `add_state_transition` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/models/a2a_protocol.py:372` |
| `all_steps` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/models/planning.py:107` |
| `ask_mode_sources` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/models/context_builder.py:337` |
| `convert_legacy_agent_card_to_a2a` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/models/a2a_protocol.py:472` |
| `convert_legacy_skill_to_a2a` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/models/a2a_protocol.py:456` |
| `find_skills_by_tag` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/models/a2a_protocol.py:307` |
| `get_primary_url` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/models/a2a_protocol.py:293` |
| `get_protocol` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/models/agent_registry.py:173` |
| `has_itsm_repo` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/models/context_builder.py:464` |
| `has_skill` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/models/a2a_protocol.py:303` |
| `is_active` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/models/context_builder.py:212` |
| `matches_input_mode` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/models/a2a_protocol.py:121` |
| `matches_input_modes` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/models/a2a_protocol.py:311` |
| `matches_output_mode` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/models/a2a_protocol.py:127` |
| `sources_for_phase` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/models/context_builder.py:295` |
| `supports_streaming` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/models/a2a_protocol.py:299` |
| `text_content` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/models/chat_completion.py:128` |
| `to_context_text` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/models/chat_completion.py:176` |

### `src/reinvention_ai_integration_hub/repositories`

_30 symbol(s); 27 documented (90% (27/30))._

| Symbol | Kind | Has docstring? | Source |
|---|---|---|---|
| `WorkflowORM` | `class` | ❌ no | `src/reinvention_ai_integration_hub/repositories/sqlalchemy_workflow_repository.py:24` |
| `get` | `function` | ❌ no | `src/reinvention_ai_integration_hub/repositories/sqlalchemy_workflow_repository.py:129` |
| `save` | `function` | ❌ no | `src/reinvention_ai_integration_hub/repositories/sqlalchemy_workflow_repository.py:58` |
| `AgentRegistryRepository` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/repositories/agent_registry_repository.py:80` |
| `SQLAlchemyWorkflowRepository` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/repositories/sqlalchemy_workflow_repository.py:42` |
| `TenantConfigRepository` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/repositories/tenant_config_repository.py:15` |
| `TenantConfigRepository` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/repositories/tenant_config_repository.py:15` |
| `WorkflowRepository` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/repositories/workflow_repository.py:8` |
| `activate_agent` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/repositories/agent_registry_repository.py:608` |
| `close` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/repositories/agent_registry_repository.py:620` |
| `create_agent` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/repositories/agent_registry_repository.py:408` |
| `create_tenant_config` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/repositories/tenant_config_repository.py:35` |
| `create_tenant_config` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/repositories/tenant_config_repository.py:35` |
| `deactivate_agent` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/repositories/agent_registry_repository.py:596` |
| `delete_agent` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/repositories/agent_registry_repository.py:541` |
| `get` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/repositories/workflow_repository.py:14` |
| `get_agent_by_id` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/repositories/agent_registry_repository.py:120` |
| `get_agents_by_provider` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/repositories/agent_registry_repository.py:324` |
| `get_agents_by_tags` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/repositories/agent_registry_repository.py:365` |
| `get_agents_by_tenant` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/repositories/agent_registry_repository.py:168` |
| `get_agents_by_type` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/repositories/agent_registry_repository.py:283` |
| `get_all_agents` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/repositories/agent_registry_repository.py:233` |
| `get_all_tenant_ids` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/repositories/tenant_config_repository.py:59` |
| `get_all_tenant_ids` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/repositories/tenant_config_repository.py:59` |
| `get_tenant_config` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/repositories/tenant_config_repository.py:23` |
| `get_tenant_config` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/repositories/tenant_config_repository.py:23` |
| `save` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/repositories/workflow_repository.py:11` |
| `update_agent` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/repositories/agent_registry_repository.py:475` |
| `update_tenant_config` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/repositories/tenant_config_repository.py:47` |
| `update_tenant_config` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/repositories/tenant_config_repository.py:47` |

### `src/reinvention_ai_integration_hub/routers`

_14 symbol(s); 14 documented (100% (14/14))._

| Symbol | Kind | Has docstring? | Source |
|---|---|---|---|
| `AgentStatusUpdate` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/routers/agents.py:19` |
| `chat_completions` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/routers/chat.py:148` |
| `chat_completions_stream` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/routers/chat.py:282` |
| `create_agent` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/routers/agents.py:77` |
| `delete_agent` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/routers/agents.py:151` |
| `get_agent` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/routers/agents.py:37` |
| `get_evaluation` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/routers/evaluation.py:15` |
| `health_check` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/routers/health.py:28` |
| `invalidate_chat_cache` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/routers/chat.py:448` |
| `list_agents` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/routers/agents.py:60` |
| `list_models` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/routers/models.py:22` |
| `reconnect_journey_stream` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/routers/chat.py:415` |
| `root` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/routers/health.py:12` |
| `update_agent_status` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/routers/agents.py:183` |

### `src/reinvention_ai_integration_hub/services`

_209 symbol(s); 160 documented (76% (160/209))._

| Symbol | Kind | Has docstring? | Source |
|---|---|---|---|
| `ConversationIntentDetector` | `class` | ❌ no | `src/reinvention_ai_integration_hub/services/conversation_intent_detector.py:242` |
| `build_cache_key` | `function` | ❌ no | `src/reinvention_ai_integration_hub/services/redis_llm_cache_service.py:1522` |
| `clear_evaluation` | `function` | ❌ no | `src/reinvention_ai_integration_hub/services/evaluation_service.py:45` |
| `close` | `function` | ❌ no | `src/reinvention_ai_integration_hub/services/execution_service_client.py:50` |
| `close` | `function` | ❌ no | `src/reinvention_ai_integration_hub/services/redis_llm_cache_service.py:2252` |
| `config` | `function` | ❌ no | `src/reinvention_ai_integration_hub/services/context_builder_service.py:336` |
| `embed` | `function` | ❌ no | `src/reinvention_ai_integration_hub/services/redis_llm_cache_service.py:644` |
| `embed_many` | `function` | ❌ no | `src/reinvention_ai_integration_hub/services/redis_llm_cache_service.py:653` |
| `ensure_dims` | `function` | ❌ no | `src/reinvention_ai_integration_hub/services/redis_llm_cache_service.py:666` |
| `get` | `function` | ❌ no | `src/reinvention_ai_integration_hub/services/redis_llm_cache_service.py:1567` |
| `get_evaluation_result` | `function` | ❌ no | `src/reinvention_ai_integration_hub/services/evaluation_service.py:41` |
| `get_evaluation_service` | `function` | ❌ no | `src/reinvention_ai_integration_hub/services/evaluation_service.py:365` |
| `get_last_trace` | `function` | ❌ no | `src/reinvention_ai_integration_hub/services/redis_llm_cache_service.py:691` |
| `get_llm_cache_service` | `function` | ❌ no | `src/reinvention_ai_integration_hub/services/redis_llm_cache_service.py:2264` |
| `get_secondary_agents` | `function` | ❌ no | `src/reinvention_ai_integration_hub/services/workflow_matching_service.py:203` |
| `get_semantic_completion` | `function` | ❌ no | `src/reinvention_ai_integration_hub/services/redis_llm_cache_service.py:1622` |
| `get_semantic_stream` | `function` | ❌ no | `src/reinvention_ai_integration_hub/services/redis_llm_cache_service.py:1880` |
| `get_text` | `function` | ❌ no | `src/reinvention_ai_integration_hub/services/redis_llm_cache_service.py:2138` |
| `get_ttl_seconds` | `function` | ❌ no | `src/reinvention_ai_integration_hub/services/redis_llm_cache_service.py:2249` |
| `handle_async_request` | `function` | ❌ no | `src/reinvention_ai_integration_hub/services/manifest_transformer.py:1145` |
| `invalidate_key` | `function` | ❌ no | `src/reinvention_ai_integration_hub/services/redis_llm_cache_service.py:2135` |
| `invalidate_tenant` | `function` | ❌ no | `src/reinvention_ai_integration_hub/services/redis_llm_cache_service.py:2204` |
| `is_approve` | `function` | ❌ no | `src/reinvention_ai_integration_hub/services/conversation_intent_detector.py:73` |
| `is_approve` | `function` | ❌ no | `src/reinvention_ai_integration_hub/services/conversation_intent_detector.py:139` |
| `is_execute` | `function` | ❌ no | `src/reinvention_ai_integration_hub/services/conversation_intent_detector.py:77` |
| `is_execute` | `function` | ❌ no | `src/reinvention_ai_integration_hub/services/conversation_intent_detector.py:143` |
| `is_journey_status` | `function` | ❌ no | `src/reinvention_ai_integration_hub/services/conversation_intent_detector.py:89` |
| `is_journey_status` | `function` | ❌ no | `src/reinvention_ai_integration_hub/services/conversation_intent_detector.py:163` |
| `is_mid_journey_query` | `function` | ❌ no | `src/reinvention_ai_integration_hub/services/conversation_intent_detector.py:171` |
| `is_modify` | `function` | ❌ no | `src/reinvention_ai_integration_hub/services/conversation_intent_detector.py:81` |
| `is_modify` | `function` | ❌ no | `src/reinvention_ai_integration_hub/services/conversation_intent_detector.py:147` |
| `is_new_journey` | `function` | ❌ no | `src/reinvention_ai_integration_hub/services/conversation_intent_detector.py:155` |
| `is_phase_output_query` | `function` | ❌ no | `src/reinvention_ai_integration_hub/services/conversation_intent_detector.py:93` |
| `is_phase_output_query` | `function` | ❌ no | `src/reinvention_ai_integration_hub/services/conversation_intent_detector.py:167` |
| `is_planning_action` | `function` | ❌ no | `src/reinvention_ai_integration_hub/services/conversation_intent_detector.py:175` |
| `is_ppt_request` | `function` | ❌ no | `src/reinvention_ai_integration_hub/services/conversation_intent_detector.py:85` |
| `is_ppt_request` | `function` | ❌ no | `src/reinvention_ai_integration_hub/services/conversation_intent_detector.py:159` |
| `is_review` | `function` | ❌ no | `src/reinvention_ai_integration_hub/services/conversation_intent_detector.py:69` |
| `is_review` | `function` | ❌ no | `src/reinvention_ai_integration_hub/services/conversation_intent_detector.py:151` |
| `is_workflow_ask_mode` | `function` | ❌ no | `src/reinvention_ai_integration_hub/services/conversation_intent_detector.py:135` |
| `pick_best_index` | `function` | ❌ no | `src/reinvention_ai_integration_hub/services/redis_llm_cache_service.py:815` |
| `primary_agent_id_for` | `function` | ❌ no | `src/reinvention_ai_integration_hub/services/workflow_matching_service.py:266` |
| `run_parsing` | `function` | ❌ no | `src/reinvention_ai_integration_hub/services/journey_builder_service.py:6545` |
| `set` | `function` | ❌ no | `src/reinvention_ai_integration_hub/services/redis_llm_cache_service.py:1585` |
| `set_text` | `function` | ❌ no | `src/reinvention_ai_integration_hub/services/redis_llm_cache_service.py:2155` |
| `store_semantic_completion` | `function` | ❌ no | `src/reinvention_ai_integration_hub/services/redis_llm_cache_service.py:1787` |
| `store_semantic_stream` | `function` | ❌ no | `src/reinvention_ai_integration_hub/services/redis_llm_cache_service.py:2041` |
| `to_execution_result` | `function` | ❌ no | `src/reinvention_ai_integration_hub/services/conversation_intent_detector.py:97` |
| `to_execution_result` | `function` | ❌ no | `src/reinvention_ai_integration_hub/services/conversation_intent_detector.py:189` |
| `AgentRegistryService` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/services/agent_registry_service.py:21` |
| `ContextBuilderService` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/services/context_builder_service.py:309` |
| `ConversationBuilderService` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/services/conversation_builder_service.py:38` |
| `ConversationSummarizer` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/services/conversation_summarizer.py:68` |
| `DocumentContent` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/services/document_retrieval_service.py:27` |
| `DocumentProcessor` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/services/document_processor.py:37` |
| `DocumentRetrievalService` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/services/document_retrieval_service.py:38` |
| `EvaluationService` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/services/evaluation_service.py:49` |
| `ExecutionIntentResult` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/services/conversation_intent_detector.py:31` |
| `ExecutionServiceClient` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/services/execution_service_client.py:24` |
| `FormMetadataExtractor` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/services/form_metadata_extractor.py:21` |
| `JourneyBuilderService` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/services/journey_builder_service.py:394` |
| `LiteLLMSemanticReranker` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/services/redis_llm_cache_service.py:674` |
| `LiteLLMTextVectorizer` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/services/redis_llm_cache_service.py:533` |
| `PlanningService` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/services/planning_service.py:36` |
| `RedisLlmCacheService` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/services/redis_llm_cache_service.py:883` |
| `SubskillClassifier` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/services/subskill_classifier.py:77` |
| `UnifiedIntentResult` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/services/conversation_intent_detector.py:40` |
| `UnifiedRoutingResult` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/services/conversation_intent_detector.py:105` |
| `WorkflowMatchingService` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/services/workflow_matching_service.py:31` |
| `WorkflowNotFoundError` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/services/planning_service.py:32` |
| `WorkflowPlanParser` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/services/workflow_plan_parser.py:176` |
| `activate_agent` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/agent_registry_service.py:415` |
| `agent_exists` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/agent_registry_service.py:451` |
| `approve` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/planning_service.py:170` |
| `approve_plan` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/execution_service_client.py:409` |
| `attach_plan` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/execution_service_client.py:392` |
| `attach_plan_and_ready` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/planning_service.py:93` |
| `build_ask_mode_context` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/context_builder_service.py:588` |
| `build_basic_context_string` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/form_metadata_extractor.py:735` |
| `build_context` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/context_builder_service.py:374` |
| `build_context_with_metadata` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/context_builder_service.py:401` |
| `build_doc_domain_hint` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/context_builder_service.py:1717` |
| `build_validated_plan` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/workflow_plan_parser.py:336` |
| `cancel_journey` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/execution_service_client.py:163` |
| `chat_completion` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/journey_builder_service.py:801` |
| `chat_completion_stream` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/journey_builder_service.py:981` |
| `classify` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/subskill_classifier.py:111` |
| `classify_ask_mode_query` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/conversation_intent_detector.py:529` |
| `classify_journey_subtype` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/conversation_intent_detector.py:1367` |
| `classify_unified_intent` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/conversation_intent_detector.py:917` |
| `classify_user_intent` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/conversation_builder_service.py:55` |
| `clean_chat_context_from_content` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/context_builder_service.py:1570` |
| `clean_project_context_from_content` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/context_builder_service.py:1517` |
| `close` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/agent_registry_service.py:446` |
| `close_execution_service_client` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/execution_service_client.py:519` |
| `complete` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/planning_service.py:209` |
| `complete_planning` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/execution_service_client.py:490` |
| `compose` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/subskill_classifier.py:182` |
| `construct_narrative_with_real_agents` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/workflow_plan_parser.py:1119` |
| `create_agent` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/agent_registry_service.py:354` |
| `create_agent` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/agent_registry_service.py:456` |
| `create_cached_hit_workflow_id` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/journey_builder_service.py:462` |
| `create_journey` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/execution_service_client.py:63` |
| `create_workflow` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/planning_service.py:78` |
| `deactivate_agent` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/agent_registry_service.py:400` |
| `delete_agent` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/agent_registry_service.py:385` |
| `detect_completed_execution_in_context` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/conversation_intent_detector.py:894` |
| `detect_explore_journey_response` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/conversation_intent_detector.py:664` |
| `detect_handoff_in_history` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/conversation_builder_service.py:94` |
| `detect_journey_phase` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/context_builder_service.py:147` |
| `detect_mid_conversation_intent` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/conversation_intent_detector.py:316` |
| `detect_ppt_response` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/conversation_intent_detector.py:611` |
| `detect_ppt_word_response` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/conversation_intent_detector.py:244` |
| `detect_skill_for_request` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/document_processor.py:279` |
| `detect_step_decision_intent` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/conversation_intent_detector.py:791` |
| `enrich_with_tavily_resources` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/resource_enrichment_service.py:212` |
| `execute_journey_stream` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/execution_service_client.py:180` |
| `execute_workflow_stream` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/journey_builder_service.py:6743` |
| `extract_chat_context_presigned_url` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/context_builder_service.py:1675` |
| `extract_chat_context_presigned_urls` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/context_builder_service.py:1576` |
| `extract_context_gathering` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/form_metadata_extractor.py:103` |
| `extract_conversation_title` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/form_metadata_extractor.py:480` |
| `extract_goal_from_messages` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/form_metadata_extractor.py:722` |
| `extract_matching_payload` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/form_metadata_extractor.py:556` |
| `extract_project_context_presigned_urls` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/context_builder_service.py:1415` |
| `extract_project_init_response` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/form_metadata_extractor.py:403` |
| `extract_step_refining` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/form_metadata_extractor.py:281` |
| `extract_workflow_id_from_context` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/form_metadata_extractor.py:662` |
| `format_documents_for_context` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/document_retrieval_service.py:857` |
| `format_validation_errors` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/workflow_plan_parser.py:539` |
| `generate` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/conversation_summarizer.py:81` |
| `get_a2a_agents` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/agent_registry_service.py:253` |
| `get_agent_by_id` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/agent_registry_service.py:96` |
| `get_agent_registry_service` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/agent_registry_service.py:476` |
| `get_agents_by_provider` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/agent_registry_service.py:207` |
| `get_agents_by_tags` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/agent_registry_service.py:270` |
| `get_agents_by_tenant` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/agent_registry_service.py:149` |
| `get_agents_by_type` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/agent_registry_service.py:178` |
| `get_agents_with_skill` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/agent_registry_service.py:300` |
| `get_all_agents` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/agent_registry_service.py:122` |
| `get_cache_stats` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/agent_registry_service.py:430` |
| `get_context_builder_service` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/context_builder_service.py:3566` |
| `get_conversation_builder_service` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/conversation_builder_service.py:109` |
| `get_conversation_summarizer` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/conversation_summarizer.py:389` |
| `get_document_retrieval_service` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/document_retrieval_service.py:900` |
| `get_execution_service_client` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/execution_service_client.py:511` |
| `get_framework_agents` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/agent_registry_service.py:337` |
| `get_hyperscalar_agents` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/agent_registry_service.py:236` |
| `get_journey_context` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/execution_service_client.py:371` |
| `get_journey_payload` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/execution_service_client.py:119` |
| `get_journey_state` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/execution_service_client.py:104` |
| `get_pinned_agent_map` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/document_processor.py:190` |
| `get_pinned_agent_overrides_map` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/document_processor.py:199` |
| `get_serialised_matches_from_json_hybrid` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/workflow_matching_service.py:136` |
| `get_skill_registry` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/document_processor.py:185` |
| `get_step_result` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/execution_service_client.py:321` |
| `get_workflow` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/planning_service.py:147` |
| `handle_conversation_turn` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/conversation_builder_service.py:72` |
| `inject_journey_context` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/document_processor.py:694` |
| `inject_passthrough_prompt` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/document_processor.py:462` |
| `inject_project_context` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/document_processor.py:747` |
| `invalidate_cache` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/agent_registry_service.py:90` |
| `is_conversational_message` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/context_builder_service.py:994` |
| `is_in_conversation_flow` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/conversation_builder_service.py:68` |
| `is_journey_approach_selection` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/conversation_intent_detector.py:840` |
| `is_new_journey_goal` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/conversation_intent_detector.py:716` |
| `is_ticket_related_intent` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/conversation_builder_service.py:63` |
| `load_context_builder_config` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/context_builder_service.py:99` |
| `match_agent_for_context_event` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/workflow_plan_parser.py:1440` |
| `on_parsing_event` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/journey_builder_service.py:6511` |
| `parse_chat_context` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/context_builder_service.py:1533` |
| `parse_project_context` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/context_builder_service.py:1379` |
| `parse_resource_intent` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/resource_enrichment_service.py:75` |
| `parse_workflow_plan_from_content` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/workflow_plan_parser.py:793` |
| `pause` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/planning_service.py:201` |
| `process_documents` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/document_processor.py:593` |
| `reconnect_workflow_stream` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/journey_builder_service.py:6958` |
| `reject` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/planning_service.py:177` |
| `reject_for_replan` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/execution_service_client.py:439` |
| `reject_for_replan` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/planning_service.py:114` |
| `reject_plan` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/execution_service_client.py:424` |
| `reload_config` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/context_builder_service.py:340` |
| `render_plan_markdown` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/workflow_plan_parser.py:556` |
| `replan` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/planning_service.py:184` |
| `resolve_ask_mode_query` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/document_retrieval_service.py:265` |
| `resume` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/planning_service.py:205` |
| `retrieve_chat_documents` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/context_builder_service.py:1808` |
| `retrieve_document` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/document_retrieval_service.py:408` |
| `retrieve_documents` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/document_retrieval_service.py:741` |
| `retrieve_project_documents` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/context_builder_service.py:1939` |
| `run_agent_matching_and_embed` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/workflow_plan_parser.py:1228` |
| `run_agent_matching_for_workflow` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/workflow_plan_parser.py:596` |
| `run_evaluation` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/evaluation_service.py:274` |
| `send_hitl_tool_response` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/execution_service_client.py:339` |
| `send_journey_input` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/execution_service_client.py:293` |
| `set_indicative_context` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/execution_service_client.py:473` |
| `shared` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/subskill_classifier.py:104` |
| `should_retrieve` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/context_builder_service.py:346` |
| `store_execution_payload` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/planning_service.py:213` |
| `stream_journey_events` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/execution_service_client.py:248` |
| `strip_hallucinated_urls` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/resource_enrichment_service.py:115` |
| `strip_resource_intent` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/resource_enrichment_service.py:103` |
| `summarize_conversation` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/document_retrieval_service.py:170` |
| `to_unified_intent_result` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/conversation_intent_detector.py:181` |
| `transform_marketplace_manifest` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/manifest_transformer.py:1277` |
| `try_extract_plan_steps` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/workflow_plan_parser.py:671` |
| `update_agent` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/agent_registry_service.py:369` |
| `update_journey` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/execution_service_client.py:134` |
| `update_thinking_state` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/execution_service_client.py:456` |

### `src/reinvention_ai_integration_hub/services/litellm_service`

_4 symbol(s); 4 documented (100% (4/4))._

| Symbol | Kind | Has docstring? | Source |
|---|---|---|---|
| `Config` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/services/litellm_service/config.py:9` |
| `get_proxy_config` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/litellm_service/config.py:41` |
| `get_sdk_config` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/litellm_service/config.py:34` |
| `sync_mcp_servers_to_db` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/litellm_service/sync_config_to_db.py:28` |

### `src/reinvention_ai_integration_hub/services/litellm_service/client`

_7 symbol(s); 7 documented (100% (7/7))._

| Symbol | Kind | Has docstring? | Source |
|---|---|---|---|
| `ConnectorType` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/services/litellm_service/client/client.py:21` |
| `LiteLLMClient` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/services/litellm_service/client/client.py:28` |
| `complete` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/litellm_service/client/client.py:75` |
| `get_available_models` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/litellm_service/client/client.py:146` |
| `health_check` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/litellm_service/client/client.py:177` |
| `stream_complete` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/litellm_service/client/client.py:112` |
| `switch_connector` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/litellm_service/client/client.py:155` |

### `src/reinvention_ai_integration_hub/services/litellm_service/connectors`

_9 symbol(s); 9 documented (100% (9/9))._

| Symbol | Kind | Has docstring? | Source |
|---|---|---|---|
| `ProxyConnector` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/services/litellm_service/connectors/proxy_connector.py:14` |
| `SDKConnector` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/services/litellm_service/connectors/sdk_connector.py:13` |
| `complete` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/litellm_service/connectors/proxy_connector.py:49` |
| `complete` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/litellm_service/connectors/sdk_connector.py:46` |
| `get_available_models` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/litellm_service/connectors/proxy_connector.py:181` |
| `get_available_models` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/litellm_service/connectors/sdk_connector.py:142` |
| `health_check` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/litellm_service/connectors/proxy_connector.py:204` |
| `stream_complete` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/litellm_service/connectors/proxy_connector.py:113` |
| `stream_complete` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/litellm_service/connectors/sdk_connector.py:97` |

### `src/reinvention_ai_integration_hub/services/litellm_service/server`

_5 symbol(s); 5 documented (100% (5/5))._

| Symbol | Kind | Has docstring? | Source |
|---|---|---|---|
| `check_and_install_dependencies` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/litellm_service/server/start_server.py:18` |
| `load_environment` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/litellm_service/server/start_server.py:69` |
| `main` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/litellm_service/server/start_server.py:226` |
| `print_error` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/litellm_service/server/start_server.py:13` |
| `start_server` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/litellm_service/server/start_server.py:88` |

### `src/reinvention_ai_integration_hub/services/temporal_service`

_8 symbol(s); 8 documented (100% (8/8))._

| Symbol | Kind | Has docstring? | Source |
|---|---|---|---|
| `TemporalClientWrapper` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/services/temporal_service/client.py:25` |
| `connect` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/temporal_service/client.py:41` |
| `disconnect` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/temporal_service/client.py:65` |
| `get_temporal_client` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/temporal_service/__init__.py:53` |
| `get_temporal_worker` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/temporal_service/__init__.py:64` |
| `is_connected` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/temporal_service/client.py:36` |
| `set_temporal_client` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/temporal_service/__init__.py:58` |
| `set_temporal_worker` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/temporal_service/__init__.py:69` |

### `src/reinvention_ai_integration_hub/services/workflow_context_source`

_5 symbol(s); 4 documented (80% (4/5))._

| Symbol | Kind | Has docstring? | Source |
|---|---|---|---|
| `get_workflow_context` | `function` | ❌ no | `src/reinvention_ai_integration_hub/services/workflow_context_source/temporal_source.py:28` |
| `TemporalWorkflowContextSource` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/services/workflow_context_source/temporal_source.py:25` |
| `WorkflowContextSource` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/services/workflow_context_source/base.py:34` |
| `get_workflow_context` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/workflow_context_source/base.py:37` |
| `get_workflow_context_source` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/services/workflow_context_source/factory.py:44` |

### `src/reinvention_ai_integration_hub/tenantconfig`

_26 symbol(s); 26 documented (100% (26/26))._

| Symbol | Kind | Has docstring? | Source |
|---|---|---|---|
| `AWSRDSPostgresAdapter` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/tenantconfig/aws_rds_postgres.py:19` |
| `AgentRegistryTable` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/tenantconfig/database.py:95` |
| `DatabaseAdapter` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/tenantconfig/adapter.py:11` |
| `MockConfigAdapter` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/tenantconfig/mock_adapter.py:29` |
| `TenantConfigTable` | `class` | ✅ yes | `src/reinvention_ai_integration_hub/tenantconfig/database.py:47` |
| `close` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/tenantconfig/adapter.py:63` |
| `close` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/tenantconfig/aws_rds_postgres.py:226` |
| `close` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/tenantconfig/mock_adapter.py:209` |
| `create_tenant_config` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/tenantconfig/adapter.py:27` |
| `create_tenant_config` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/tenantconfig/aws_rds_postgres.py:109` |
| `create_tenant_config` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/tenantconfig/mock_adapter.py:142` |
| `get_all_agent_registries` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/tenantconfig/mock_adapter.py:131` |
| `get_all_tenant_configs` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/tenantconfig/mock_adapter.py:113` |
| `get_all_tenant_ids` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/tenantconfig/adapter.py:53` |
| `get_all_tenant_ids` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/tenantconfig/aws_rds_postgres.py:205` |
| `get_all_tenant_ids` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/tenantconfig/mock_adapter.py:197` |
| `get_database_adapter` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/tenantconfig/factory.py:18` |
| `get_db` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/tenantconfig/database.py:159` |
| `get_db_session` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/tenantconfig/database.py:168` |
| `get_tenant_config` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/tenantconfig/adapter.py:14` |
| `get_tenant_config` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/tenantconfig/aws_rds_postgres.py:30` |
| `get_tenant_config` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/tenantconfig/mock_adapter.py:89` |
| `init_db` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/tenantconfig/database.py:173` |
| `update_tenant_config` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/tenantconfig/adapter.py:40` |
| `update_tenant_config` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/tenantconfig/aws_rds_postgres.py:157` |
| `update_tenant_config` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/tenantconfig/mock_adapter.py:165` |

### `src/reinvention_ai_integration_hub/utils`

_36 symbol(s); 9 documented (25% (9/36))._

| Symbol | Kind | Has docstring? | Source |
|---|---|---|---|
| `build_control_team_payload` | `function` | ❌ no | `src/reinvention_ai_integration_hub/utils/control_team_event_emitter.py:1222` |
| `build_event_context` | `function` | ❌ no | `src/reinvention_ai_integration_hub/utils/control_team_event_emitter.py:838` |
| `emit_control_team_event` | `function` | ❌ no | `src/reinvention_ai_integration_hub/utils/control_team_event_emitter.py:1329` |
| `emit_event` | `function` | ❌ no | `src/reinvention_ai_integration_hub/utils/control_team_event_emitter.py:865` |
| `emit_internal_error_event` | `function` | ❌ no | `src/reinvention_ai_integration_hub/utils/control_team_event_emitter.py:812` |
| `emit_journey_execution_completed_event` | `function` | ❌ no | `src/reinvention_ai_integration_hub/utils/control_team_event_emitter.py:1019` |
| `emit_journey_execution_started_event` | `function` | ❌ no | `src/reinvention_ai_integration_hub/utils/control_team_event_emitter.py:996` |
| `emit_step_execution_completed_event` | `function` | ❌ no | `src/reinvention_ai_integration_hub/utils/control_team_event_emitter.py:1086` |
| `emit_step_execution_failed_event` | `function` | ❌ no | `src/reinvention_ai_integration_hub/utils/control_team_event_emitter.py:1126` |
| `emit_step_execution_retry_event` | `function` | ❌ no | `src/reinvention_ai_integration_hub/utils/control_team_event_emitter.py:1158` |
| `emit_step_execution_started_event` | `function` | ❌ no | `src/reinvention_ai_integration_hub/utils/control_team_event_emitter.py:1050` |
| `emit_stream_completed_event` | `function` | ❌ no | `src/reinvention_ai_integration_hub/utils/control_team_event_emitter.py:963` |
| `emit_stream_started_event` | `function` | ❌ no | `src/reinvention_ai_integration_hub/utils/control_team_event_emitter.py:942` |
| `extract_bearer_token` | `function` | ❌ no | `src/reinvention_ai_integration_hub/utils/control_team_event_emitter.py:215` |
| `extract_trace_id` | `function` | ❌ no | `src/reinvention_ai_integration_hub/utils/control_team_event_emitter.py:208` |
| `get_event_chat_id` | `function` | ❌ no | `src/reinvention_ai_integration_hub/utils/control_team_event_emitter.py:657` |
| `get_event_jwt_token` | `function` | ❌ no | `src/reinvention_ai_integration_hub/utils/control_team_event_emitter.py:633` |
| `get_event_session_id` | `function` | ❌ no | `src/reinvention_ai_integration_hub/utils/control_team_event_emitter.py:645` |
| `get_event_trace_id` | `function` | ❌ no | `src/reinvention_ai_integration_hub/utils/control_team_event_emitter.py:669` |
| `reset_event_chat_id` | `function` | ❌ no | `src/reinvention_ai_integration_hub/utils/control_team_event_emitter.py:653` |
| `reset_event_jwt_token` | `function` | ❌ no | `src/reinvention_ai_integration_hub/utils/control_team_event_emitter.py:629` |
| `reset_event_session_id` | `function` | ❌ no | `src/reinvention_ai_integration_hub/utils/control_team_event_emitter.py:641` |
| `reset_event_trace_id` | `function` | ❌ no | `src/reinvention_ai_integration_hub/utils/control_team_event_emitter.py:665` |
| `set_event_chat_id` | `function` | ❌ no | `src/reinvention_ai_integration_hub/utils/control_team_event_emitter.py:649` |
| `set_event_jwt_token` | `function` | ❌ no | `src/reinvention_ai_integration_hub/utils/control_team_event_emitter.py:623` |
| `set_event_session_id` | `function` | ❌ no | `src/reinvention_ai_integration_hub/utils/control_team_event_emitter.py:637` |
| `set_event_trace_id` | `function` | ❌ no | `src/reinvention_ai_integration_hub/utils/control_team_event_emitter.py:661` |
| `emit_http_error_event` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/utils/control_team_event_emitter.py:767` |
| `remember_event_jwt_context` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/utils/control_team_event_emitter.py:673` |
| `sanitize_product_caller` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/utils/validation.py:145` |
| `sanitize_trace_id` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/utils/validation.py:123` |
| `sanitize_transaction_id` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/utils/validation.py:140` |
| `validate_product_caller` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/utils/validation.py:64` |
| `validate_trace_id` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/utils/validation.py:28` |
| `validate_transaction_id` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/utils/validation.py:46` |
| `validated_optional_headers` | `function` | ✅ yes | `src/reinvention_ai_integration_hub/utils/validation.py:93` |
