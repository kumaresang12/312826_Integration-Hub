# Multi-tenant agentic AI orchestration / integration hub — LLM chat completions, journey (workflow) planning and durable execution, MCP tool and A2A agent invocation, with ITSM and marketplace agent integrations Documentation — Per-module quality bands

One row per module. Banding scheme matches Code Health and Security so reviewer surfaces feel consistent: 🟢 ≥ 90%, 🟡 ≥ 70%, 🟠 ≥ 40%, 🔴 < 40%. Empty cells (—) mean the signal isn't measurable for that module — typically zero documentable symbols, or a language whose docstring detector hasn't shipped.

| Module | Test cov | Doc cov | README | Symbols |
|---|---|---|---|---|
| `.github/instructions` | — | — | 🔴 no | 0 public |
| `.github/workflows` | — | — | 🔴 no | 0 public |
| `backend/src/app/models` | — | — | 🔴 no | 0 public |
| `bruno-collection/Execution Service` | — | — | 🔴 no | 0 public |
| `bruno-collection/Execution Service/environments` | — | — | 🔴 no | 0 public |
| `bruno-collection/Marketplace API` | — | — | 🔴 no | 0 public |
| `bruno-collection/jounery builder service` | — | — | 🔴 no | 0 public |
| `config` | — | — | 🟢 yes | 0 public |
| `db_configration` | 🔴 12% | 🟡 87% | 🔴 no | 8 public |
| `deploy` | — | — | 🔴 no | 0 public |
| `docs` | — | — | 🔴 no | 0 public |
| `event-library` | — | — | 🟢 yes | 0 public |
| `event-library/src/event_library` | 🟡 81% | 🟠 63% | 🔴 no | 11 public |
| `event-library/tests` | — | — | 🔴 no | 0 public |
| `k8s` | — | — | 🔴 no | 0 public |
| `k8s/base` | — | — | 🔴 no | 0 public |
| `k8s/overlays/development` | — | — | 🔴 no | 0 public |
| `k8s/overlays/performance` | — | — | 🔴 no | 0 public |
| `k8s/overlays/production` | — | — | 🔴 no | 0 public |
| `k8s/overlays/sandbox` | — | — | 🔴 no | 0 public |
| `k8s/overlays/test` | — | — | 🔴 no | 0 public |
| `migrations` | 🔴 0% | 🟢 100% | 🟢 yes | 2 public |
| `migrations/seed_data/demo01` | — | — | 🔴 no | 0 public |
| `migrations/seed_data/demo02` | — | — | 🔴 no | 0 public |
| `migrations/seed_data/dev01` | — | — | 🔴 no | 0 public |
| `migrations/seed_data/devops11` | — | — | 🔴 no | 0 public |
| `migrations/seed_data/uat01` | — | — | 🔴 no | 0 public |
| `migrations/versions` | 🟠 50% | 🟡 88% | 🔴 no | 18 public |
| `scripts` | 🔴 0% | 🟢 100% | 🔴 no | 1 public |
| `skills` | — | — | 🟢 yes | 0 public |
| `skills/subskills` | — | — | 🟢 yes | 0 public |
| `spikes/HUB-001` | — | — | 🟢 yes | 0 public |
| `spikes/HUB-001/backend` | 🟠 50% | 🟠 50% | 🔴 no | 2 public |
| `spikes/HUB-001/backend/app` | — | — | 🔴 no | 0 public |
| `spikes/HUB-001/backend/app/core` | 🔴 0% | 🟢 100% | 🔴 no | 1 public |
| `spikes/HUB-001/backend/app/schemas` | 🔴 36% | 🟡 73% | 🔴 no | 19 public |
| `spikes/HUB-001/backend/app/services` | 🔴 33% | 🟢 91% | 🔴 no | 36 public |
| `spikes/HUB-001/backend/app/templates` | 🟢 100% | 🟢 100% | 🔴 no | 1 public |
| `spikes/HUB-001/helm` | — | — | 🔴 no | 0 public |
| `spikes/HUB-001/k8s` | — | — | 🔴 no | 0 public |
| `spikes/HUB-001/tests` | — | — | 🔴 no | 0 public |
| `spikes/HUB-002` | — | — | 🟢 yes | 0 public |
| `spikes/HUB-002/inputs` | — | — | 🔴 no | 0 public |
| `spikes/HUB-002/mcp-client` | 🟠 57% | 🟢 100% | 🟢 yes | 7 public |
| `spikes/HUB-002/mcp-server` | 🔴 9% | 🟡 76% | 🟢 yes | 21 public |
| `spikes/HUB-002/rest-api` | 🟠 42% | 🟢 100% | 🟢 yes | 7 public |
| `spikes/HUB-002/tests` | — | — | 🔴 no | 0 public |
| `spikes/HUB-003` | 🟢 100% | 🟢 100% | 🟢 yes | 1 public |
| `spikes/HUB-003/compiled_outputs` | — | — | 🔴 no | 0 public |
| `spikes/HUB-003/compiler` | 🔴 16% | 🟢 100% | 🔴 no | 31 public |
| `spikes/HUB-003/manifests` | — | — | 🔴 no | 0 public |
| `spikes/HUB-003/schemas` | — | — | 🔴 no | 0 public |
| `spikes/HUB-003/temporal_executor` | 🔴 33% | 🟢 100% | 🟢 yes | 18 public |
| `spikes/HUB-003/tests` | — | — | 🔴 no | 0 public |
| `spikes/HUB-004` | 🔴 0% | 🟢 100% | 🟢 yes | 1 public |
| `spikes/HUB-004/consumer` | 🟡 85% | 🔴 14% | 🔴 no | 7 public |
| `spikes/HUB-004/producer` | 🟡 75% | 🟠 50% | 🔴 no | 4 public |
| `spikes/HUB-004/schemas` | — | — | 🔴 no | 0 public |
| `spikes/HUB-004/scripts` | — | — | 🔴 no | 0 public |
| `spikes/HUB-004/tests` | — | — | 🔴 no | 0 public |
| `spikes/HUB-006` | 🔴 33% | 🟢 100% | 🔴 no | 3 public |
| `spikes/HUB-006/audit` | 🟠 45% | 🟢 100% | 🔴 no | 11 public |
| `spikes/HUB-006/config` | 🔴 0% | 🟢 100% | 🔴 no | 14 public |
| `spikes/HUB-006/connectors` | 🟠 50% | 🟢 100% | 🔴 no | 6 public |
| `spikes/HUB-006/gateway` | 🔴 0% | 🟢 100% | 🔴 no | 2 public |
| `spikes/HUB-006/hub` | 🟠 66% | 🟢 100% | 🔴 no | 3 public |
| `spikes/HUB-006/policy` | 🟠 50% | 🟢 100% | 🔴 no | 6 public |
| `spikes/HUB-006/shim` | 🟠 45% | 🟢 100% | 🔴 no | 11 public |
| `spikes/HUB-006/tests` | — | — | 🔴 no | 0 public |
| `spikes/SHARED-001` | 🟢 100% | 🟢 100% | 🟢 yes | 1 public |
| `spikes/SHARED-001/api` | 🔴 28% | 🟢 100% | 🔴 no | 7 public |
| `spikes/SHARED-001/enforcement` | 🟢 100% | 🟢 100% | 🔴 no | 3 public |
| `spikes/SHARED-001/metadata` | 🟠 66% | 🟢 100% | 🔴 no | 6 public |
| `spikes/SHARED-001/regions` | 🟠 62% | 🟢 100% | 🔴 no | 16 public |
| `spikes/SHARED-001/router` | 🟡 75% | 🟢 100% | 🔴 no | 4 public |
| `spikes/SHARED-001/tests` | — | — | 🔴 no | 0 public |
| `spikes/SHARED-002` | — | — | 🟢 yes | 0 public |
| `spikes/SHARED-002/configs` | — | — | 🔴 no | 0 public |
| `spikes/SHARED-002/configs/opa` | — | — | 🔴 no | 0 public |
| `spikes/SHARED-002/scripts` | — | — | 🔴 no | 0 public |
| `spikes/SHARED-002/services` | — | — | 🔴 no | 0 public |
| `spikes/SHARED-002/services/hub` | 🔴 33% | 🔴 33% | 🔴 no | 3 public |
| `spikes/SHARED-002/services/memory` | 🔴 25% | 🔴 0% | 🔴 no | 4 public |
| `src/execution_service` | 🔴 0% | 🟢 100% | 🟢 yes | 4 public |
| `src/execution_service/core` | 🔴 5% | 🟢 96% | 🔴 no | 54 public |
| `src/execution_service/executor` | 🔴 26% | 🟡 84% | 🟢 yes | 72 public |
| `src/execution_service/executor/temporal` | 🔴 9% | 🟢 95% | 🟢 yes | 62 public |
| `src/execution_service/models` | 🔴 0% | 🟢 100% | 🔴 no | 12 public |
| `src/execution_service/repositories` | 🟡 76% | 🟢 100% | 🔴 no | 13 public |
| `src/execution_service/routers` | 🔴 4% | 🟡 82% | 🔴 no | 23 public |
| `src/execution_service/services` | 🔴 0% | 🟢 100% | 🔴 no | 13 public |
| `src/execution_service/utils` | 🔴 0% | 🟢 100% | 🔴 no | 4 public |
| `src/reinvention_ai_integration_hub` | 🔴 25% | 🟢 100% | 🟢 yes | 4 public |
| `src/reinvention_ai_integration_hub/agent_matching` | 🟠 45% | 🟢 100% | 🔴 no | 11 public |
| `src/reinvention_ai_integration_hub/agent_matching/a2a` | 🔴 0% | 🟡 88% | 🔴 no | 50 public |
| `src/reinvention_ai_integration_hub/auth` | 🔴 33% | 🟢 100% | 🔴 no | 6 public |
| `src/reinvention_ai_integration_hub/core` | 🔴 10% | 🟡 75% | 🔴 no | 64 public |
| `src/reinvention_ai_integration_hub/executor` | 🔴 0% | 🟢 100% | 🔴 no | 8 public |
| `src/reinvention_ai_integration_hub/helpers` | 🔴 2% | 🟢 100% | 🔴 no | 78 public |
| `src/reinvention_ai_integration_hub/models` | 🔴 16% | 🟡 87% | 🔴 no | 106 public |
| `src/reinvention_ai_integration_hub/prompts` | — | — | 🔴 no | 0 public |
| `src/reinvention_ai_integration_hub/repositories` | 🟠 53% | 🟢 90% | 🔴 no | 30 public |
| `src/reinvention_ai_integration_hub/routers` | 🔴 28% | 🟢 100% | 🔴 no | 14 public |
| `src/reinvention_ai_integration_hub/services` | 🔴 33% | 🟡 76% | 🟢 yes | 205 public |
| `src/reinvention_ai_integration_hub/services/litellm_service` | 🟡 75% | 🟢 100% | 🟢 yes | 4 public |
| `src/reinvention_ai_integration_hub/services/litellm_service/client` | 🟠 57% | 🟢 100% | 🔴 no | 7 public |
| `src/reinvention_ai_integration_hub/services/litellm_service/connectors` | 🟠 66% | 🟢 100% | 🔴 no | 9 public |
| `src/reinvention_ai_integration_hub/services/litellm_service/server` | 🔴 20% | 🟢 100% | 🔴 no | 5 public |
| `src/reinvention_ai_integration_hub/services/litellm_service/test` | — | — | 🔴 no | 0 public |
| `src/reinvention_ai_integration_hub/services/litellm_service/test/data` | — | — | 🔴 no | 0 public |
| `src/reinvention_ai_integration_hub/services/litellm_service/test/output` | — | — | 🔴 no | 0 public |
| `src/reinvention_ai_integration_hub/services/temporal_service` | 🔴 12% | 🟢 100% | 🟢 yes | 8 public |
| `src/reinvention_ai_integration_hub/services/workflow_context_source` | 🔴 0% | 🟡 80% | 🔴 no | 5 public |
| `src/reinvention_ai_integration_hub/tenantconfig` | 🔴 23% | 🟢 100% | 🔴 no | 26 public |
| `src/reinvention_ai_integration_hub/utils` | 🟠 52% | 🔴 25% | 🔴 no | 36 public |
| `tests` | — | — | 🔴 no | 0 public |
| `tests/data` | — | — | 🔴 no | 0 public |
