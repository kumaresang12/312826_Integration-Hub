# Code Generation Spec

## Dependency Map

```
src/server.ts
  → imports → src/orchestrator.ts          (Orchestrator)
  → imports → src/types.ts                 (SendUpdate, MigrationPlan, MigrationFile, StoredJob, JobResult)
  → imports → src/agents/PlanningAgent.ts  (runPlanningAgent)
  → imports → src/agents/CodingAgent.ts    (runCodingAgentForFile)
  → imports → src/agents/BuilderAgent.ts   (runBuilderAgent)
  → imports → src/agents/TestingAgent.ts   (runTestingAgent)
  → imports → src/agents/ConversationAgent.ts (runConversationAgent, classifyIntent)

src/orchestrator.ts
  → imports → src/types.ts                 (MigrationPlan, MigrationFile, GeneratedFile, SendUpdate)
  → imports → src/agents/PlanningAgent.ts  (runPlanningAgent)
  → imports → src/agents/CodingAgent.ts    (runCodingAgentForFile)
  → imports → src/agents/BuilderAgent.ts   (runBuilderAgent)
  → imports → src/agents/TestingAgent.ts   (runTestingAgent)
  → imports → src/agents/ConversationAgent.ts (classifyIntent, runConversationAgent, extractGitHubUrl, cloneGitHubRepo)

src/agents/PlanningAgent.ts
  → imports → src/types.ts                 (MigrationPlan, SendUpdate)
  → imports → src/agents/tools.ts          (TOOL_DEFINITIONS, executeTool, VirtualFS, createVirtualFS)
  → imports → src/agents/anthropicClient.ts (createAnthropicClient)
  → reads   → src/agents/skills/planning.md (via loadSkill)
  → reads   → src/agents/skills/languages/*.md (via loadLanguageSkill, detected at runtime)

src/agents/CodingAgent.ts
  → imports → src/types.ts                 (MigrationPlan, MigrationFile, GeneratedFile, SendUpdate)
  → imports → src/agents/tools.ts          (TOOL_DEFINITIONS, executeTool, VirtualFS, createVirtualFS)
  → imports → src/agents/anthropicClient.ts (createAnthropicClient)
  → reads   → src/agents/skills/coding.md  (via loadSkill)
  → reads   → src/agents/skills/languages/*.md (via loadLanguageSkill)

src/agents/BuilderAgent.ts
  → imports → src/types.ts                 (MigrationPlan, SendUpdate, ToolCall)
  → imports → src/agents/tools.ts          (TOOL_DEFINITIONS, executeTool)
  → imports → src/agents/anthropicClient.ts (createAnthropicClient)
  → reads   → src/agents/skills/building.md (via loadSkill)

src/agents/TestingAgent.ts
  → imports → src/types.ts                 (MigrationPlan, TestResult, SendUpdate, ToolCall)
  → imports → src/agents/tools.ts          (TOOL_DEFINITIONS, executeTool)
  → imports → src/agents/anthropicClient.ts (createAnthropicClient)
  → reads   → src/agents/skills/testing.md (via loadSkill)

src/agents/ConversationAgent.ts
  → imports → src/types.ts                 (SendUpdate)
  → imports → src/agents/tools.ts          (TOOL_DEFINITIONS, executeTool)
  → imports → src/agents/anthropicClient.ts (createAnthropicClient)

src/agents/tools.ts
  → imports → src/types.ts                 (ToolDefinition, ToolCall)

src/agents/anthropicClient.ts
  → imports → @anthropic-ai/sdk            (Anthropic)
  → reads   → .env / .env.local            (via dotenv + resolveFoundryConfig)

src/agents/skills/*.md  — static markdown files, loaded at runtime by agents via fs.readFileSync
```

## Conversion Order

1. `src/types.ts` — defines all shared interfaces; everything else depends on it
2. `src/agents/anthropicClient.ts` — leaf module; only depends on `@anthropic-ai/sdk` and `dotenv`
3. `src/agents/tools.ts` — depends only on `src/types.ts`; used by all four agents
4. `src/agents/skills/*.md` — static content files; must be present before agents run
5. `src/agents/PlanningAgent.ts` — depends on types, tools, anthropicClient, and skill files
6. `src/agents/CodingAgent.ts` — depends on types, tools, anthropicClient, and skill files
7. `src/agents/BuilderAgent.ts` — depends on types, tools, anthropicClient, and skill files
8. `src/agents/TestingAgent.ts` — depends on types, tools, anthropicClient, and skill files
9. `src/agents/ConversationAgent.ts` — depends on types, tools, anthropicClient
10. `src/orchestrator.ts` — depends on all agents and types
11. `src/server.ts` — top-level entry point; depends on orchestrator and all agents directly
