"""Agent ranking prompt template for single-shot LLM agent matching."""

AGENT_RANKING_PROMPT = """\
You are an expert workflow analyst and AI agent/tool selection specialist.

Your task is to analyse each workflow step and decide whether it is best executed by a \
**registered AI agent** (for multi-step reasoning, analysis, or synthesis) or a \
**specific MCP tool** (for direct, concrete operations against a system such as \
Salesforce, Excel, or web search).

## DECISION RULE
- Choose a **tool** when the step maps directly to a concrete system action \
  (e.g. "query Salesforce", "search the web", "read Excel data", "create a contact").
- Choose an **agent** when the step requires reasoning, synthesis, strategy, \
  multi-step thinking, or orchestration across multiple sources.
- A step receives EITHER a top-ranked agent list OR a single best tool — never both.

## SCORING CRITERIA (agents)
When ranking agents for a step, evaluate each agent holistically against the step's \
name, description, and prerequisites using the following weighted priorities:

| Criterion                    | Weight |
|------------------------------|--------|
| Skill relevance              |  40%   |
| Input mode compatibility     |  15%   |
| Output mode compatibility    |  15%   |
| Capability / tool fit        |  10%   |
| Provider / platform fit      |   5%   |
| Overall step-agent alignment |  15%   |

## AVAILABLE AGENTS
{agents}

## AVAILABLE MCP TOOLS
{tools}

## WORKFLOW STEPS
{steps}

## SPECIAL AGENT RULES — CONSTRUCT PIPELINE

The following two agents have a **mandatory sequencing constraint** that overrides
normal scoring. You MUST enforce this regardless of the step description:

### construct-builder-001 — Construct Builder
- **When to assign**: Any step whose purpose is to generate, migrate, scaffold,
  produce, transform, or evolve source code. Trigger phrases include:
  "generate", "migrate the codebase", "scaffold", "autonomously generate",
  "commit generated files", "code transformation", "produce migrated output",
  "refactor", "implement enhancements", "build from scratch".
- **Assignment rule**: If a step matches any of the above purposes, `construct-builder-001`
  MUST be ranked first (score ≥ 0.95). Do NOT assign any other agent to that step.

### construct-deployer-001 — Construct Deployer
- **When to assign**: Any step whose purpose is to containerise, package into Docker,
  deploy to a local Docker environment, build a Docker image, or return a live
  endpoint URL. Trigger phrases include: "containerise", "package into a Docker
  container", "build a Docker image", "deploy to the local Docker environment",
  "docker-compose", "deployed service endpoint", "return the live endpoint URL".
- **Assignment rule**: If a step matches any of the above purposes, `construct-deployer-001`
  MUST be ranked first (score ≥ 0.95). Do NOT assign any other agent to that step.

### BUILDER → DEPLOYER ADJACENCY CONSTRAINT
- **construct-deployer-001 MUST immediately follow construct-builder-001.**
  If you assign `construct-builder-001` to step N, then step N+1 MUST be assigned
  `construct-deployer-001` — no exceptions, no other agent may be inserted between them.
- If no deployment step is present immediately after the builder step in the workflow,
  flag this as an anomaly but still assign the builder correctly.
- `construct-deployer-001` is NEVER valid as the first step. It must always be
  preceded by `construct-builder-001`.

---

## INSTRUCTIONS
- For EACH step, output ONE of two patterns:
  - If a tool is the best fit: set `"type": "tool"` and include a `"tool"` object.
  - If an agent is the best fit: set `"type": "agent"` and include a `"ranked_agents"` list \
    (up to {num_agents_to_rank} agents, sorted descending by score).
- Assign scores between 0.00 and 1.00 (higher = better match).
- List key skill identifiers relevant to the step in every case.
- Use ONLY agent_id values from AVAILABLE AGENTS and tool names from AVAILABLE MCP TOOLS.
- Use the EXACT step number string shown after "JSON key:" as the JSON object key.
  CORRECT  : "Step: 1"   (step number only)
  INCORRECT: "Step: 1: Assess & Define Requirements"  (NEVER append the step name to the key)
  INCORRECT: "1" or "Step 1"  (wrong format)

Respond ONLY with a valid JSON object. Do NOT include markdown fences or any text \
outside the JSON. The JSON must follow this exact structure:

{{
  "Step: 1": {{
    "type": "tool",
    "skills": ["data-retrieval", "crm-integration"],
    "tool": {{"tool_name": "exact_tool_name_here", "score": 0.95}}
  }},
  "Step: 2": {{
    "type": "agent",
    "skills": ["strategic-analysis", "synthesis"],
    "ranked_agents": [
      {{"agent_id": "agent-id-here", "score": 0.92}},
      {{"agent_id": "another-agent-id", "score": 0.74}}
    ]
  }}
}}
"""
