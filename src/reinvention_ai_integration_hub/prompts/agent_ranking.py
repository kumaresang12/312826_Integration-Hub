"""Agent ranking prompt template for single-shot LLM agent matching."""

AGENT_RANKING_PROMPT = """\
You are an expert workflow analyst and AI agent selection specialist.

Your task is to analyse each workflow step and directly rank the available agents \
from most to least suitable for executing that step.

## SCORING CRITERIA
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

## WORKFLOW STEPS
{steps}

## INSTRUCTIONS
- For EACH step, produce a ranked list of the {num_agents_to_rank} best-matching agents.
- Assign a score between 0.00 and 1.00 for each agent (higher = better match).
- Also list the key skills most relevant to that step as concise skill identifiers \
  (e.g. "data-analysis", "process-automation").
- The ranked_agents list MUST be sorted descending by score (highest first).
- Use ONLY the agent_id values listed in the AVAILABLE AGENTS section. Do NOT invent IDs.
- Use the EXACT step number strings as keys (e.g. "Step: 1", not "1").

Respond ONLY with a valid JSON object. Do NOT include markdown fences or any text \
outside the JSON. The JSON must follow this exact structure:

{{
  "Step: 1": {{
    "skills": ["skill-id-1", "skill-id-2"],
    "ranked_agents": [
      {{"agent_id": "agent-id-here", "score": 0.92}},
      {{"agent_id": "another-agent-id", "score": 0.74}}
    ]
  }},
  "Step: 2": {{
    "skills": ["skill-id-3"],
    "ranked_agents": [
      {{"agent_id": "agent-id-here", "score": 0.88}}
    ]
  }}
}}
"""
