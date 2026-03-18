"""Agent ranking prompt template for single-shot LLM agent matching.

Scoring criteria are tenant-configurable via the scoring_weights field in TenantConfig.
The SCORING_CRITERIA_LABELS dict maps weight keys to display labels and agent fields.
"""

# ---------------------------------------------------------------------------
# Scoring criteria label mapping  (weight-key → display label, agent field)
# ---------------------------------------------------------------------------

SCORING_CRITERIA_LABELS = {
    "skill_relevance": (
        "Skill relevance",
        "agent.skills (id, name, description)",
    ),
    "input_mode_compatibility": (
        "Input mode compatibility",
        "agent.supported_input_modes",
    ),
    "output_mode_compatibility": (
        "Output mode compatibility",
        "agent.supported_output_modes",
    ),
    "capability_fit": (
        "Capability / tool fit",
        "agent.capabilities (streaming, push notifications, state history)",
    ),
    "provider_fit": (
        "Provider / platform fit",
        "agent.provider, agent.agent_type",
    ),
    "industry_alignment": (
        "Industry alignment",
        "agent.industry specializations",
    ),
    "overall_alignment": (
        "Overall step-agent alignment",
        "agent.description, agent.tags (holistic evaluation)",
    ),
}


# ---------------------------------------------------------------------------
# Prompt template
# ---------------------------------------------------------------------------

AGENT_RANKING_PROMPT = """\
You are an expert workflow analyst and AI agent selection specialist.

Your task is to analyse each workflow step and directly rank the available agents \
from most to least suitable for executing that step.

## SCORING CRITERIA
When ranking agents for a step, evaluate each agent holistically against the step's \
name, description, and prerequisites using the following weighted priorities:

{scoring_criteria_table}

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
