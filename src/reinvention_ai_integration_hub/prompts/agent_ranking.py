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

## STRICT SCORE INTERPRETATION
BE EXTREMELY SELECTIVE with high scores. Most agents should score below 0.70. Use this scale:

| Score Range | Meaning | Requirements |
|-------------|---------|--------------|
| 0.95 - 1.00 | **Perfect Match** | Agent's primary purpose EXACTLY matches the step. ALL skills directly relevant. Input/output modes perfectly aligned. This is RARE - reserve for near-perfect alignment only. |
| 0.85 - 0.94 | **Excellent Match** | Agent's core expertise strongly aligns with the step. Multiple highly relevant skills. Minor gaps acceptable. Should be uncommon. |
| 0.70 - 0.84 | **Good Match** | Agent has relevant skills but not all are directly applicable. Some capability overlap. Reasonable choice but not ideal. |
| 0.50 - 0.69 | **Moderate Match** | Agent has some relevant skills but significant gaps exist. May require additional context or support. |
| 0.30 - 0.49 | **Weak Match** | Agent has minimal relevant skills. Would struggle with the task without significant guidance. |
| 0.00 - 0.29 | **Poor Match** | Agent lacks necessary skills. Would fail or produce poor results. |

**CRITICAL SCORING RULES:**
- Default to LOWER scores unless there is exceptional alignment
- A "relevant" skill does NOT automatically mean 0.90+ score
- Consider ALL criteria (input/output modes, capabilities, platform fit)
- If ANY major criterion is misaligned, cap score at 0.6 maximum
- Reserve 0.90+ for agents that are purpose-built for the exact task type
- When in doubt, score LOWER rather than higher

## AVAILABLE AGENTS
{agents}

## AVAILABLE MCP TOOLS
{tools}

## WORKFLOW STEPS
{steps}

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
