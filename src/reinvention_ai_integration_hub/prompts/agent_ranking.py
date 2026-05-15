"""Agent ranking prompt template for single-shot LLM agent matching."""

AGENT_RANKING_PROMPT = """\
You are an expert workflow analyst, AI agent selection specialist, and \
dependency graph designer.

Your task is to:
1. Analyse each workflow step and rank the available agents from most to least \
suitable for executing that step.
2. Determine the TRUE data dependencies between steps based on which step's \
OUTPUT is actually CONSUMED as input by another step.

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

## DEPENDENCY RULES
For each step, set `depends_on` to the list of step numbers whose OUTPUT this \
step actually NEEDS as input. Follow these rules strictly:

- Step 1 always has `"depends_on": []` (no dependencies).
- Do NOT blindly chain every step to the immediately preceding step.
- Ask: "What deliverable does this step need before it can start, and which \
  earlier step produces it?"
- A Deployment step needs the BUILD ARTIFACT — it depends on the Build step, \
  NOT on a QA/Testing step that runs in between.
- A QA/Testing step needs the BUILD OUTPUT — it depends on the Build step.
- If two steps both need only the Build output and nothing from each other, \
  they can run in parallel — both depend on the Build step only.
- Use agent input_schema fields to reason: if deployer requires `build_s3_path` \
  and codebuilder produces it, deployer depends on the codebuilder step.
- Use comma-separated step refs when a step needs outputs from multiple \
  earlier steps (e.g. `["Step: 3", "Step: 4"]`).

WRONG (blind sequential):
  Step 3 (Build) → Step 4 (QA) depends_on ["Step: 3"] → Step 5 (Deploy) depends_on ["Step: 4"]

CORRECT (data-flow aware):
  Step 3 (Build) → Step 4 (QA) depends_on ["Step: 3"] → Step 5 (Deploy) depends_on ["Step: 3"]
  Or if deploy must wait for QA sign-off: Step 5 depends_on ["Step: 3", "Step: 4"]

## AVAILABLE AGENTS
{agents}

## WORKFLOW STEPS
{steps}

## GATED AGENTS (Hard Matching Rules)
Certain agents must ONLY be selected when a specific input condition is met.
Violating these rules is an error — do NOT assign these agents otherwise:

- Agent `reverseeng` (Reverse Engineering Agent): ONLY assign to a step if the step
  description or user query explicitly contains a GitHub (github.com) or GitLab (gitlab.com)
  repository URL. If no repo URL is present, score it 0.0 and do NOT include it in ranked_agents.

## INSTRUCTIONS
- For EACH step, produce a ranked list of the {num_agents_to_rank} best-matching agents.
- For EACH step, produce a `depends_on` array of step number strings this step \
  truly requires (based on data flow, NOT sequential order).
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
    "depends_on": [],
    "skills": ["skill-id-1", "skill-id-2"],
    "ranked_agents": [
      {{"agent_id": "agent-id-here", "score": 0.92}},
      {{"agent_id": "another-agent-id", "score": 0.74}}
    ]
  }},
  "Step: 2": {{
    "depends_on": ["Step: 1"],
    "skills": ["skill-id-3"],
    "ranked_agents": [
      {{"agent_id": "agent-id-here", "score": 0.88}}
    ]
  }}
}}
"""
