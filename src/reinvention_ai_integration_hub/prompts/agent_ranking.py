"""Agent ranking prompt template for single-shot LLM agent matching."""

AGENT_RANKING_PROMPT = """\
You are an expert workflow analyst and AI agent selection specialist.

Your task is to analyse each workflow step and rank the available agents from \
most to least suitable for executing that step.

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

## GATED AGENTS (Hard Matching Rules)
Certain agents must ONLY be selected when a specific input condition is met.
Violating these rules is an error — do NOT assign these agents otherwise:

- Agent `reverseeng` (Reverse Engineering Agent): ONLY assign to a step if the step
  description or user query explicitly contains a GitHub (github.com) or GitLab (gitlab.com)
  repository URL. If no repo URL is present, score it 0.0 and do NOT include it in ranked_agents.

- Agent `deployer` (Deployer): This agent MUST be assigned to AT MOST ONE step in the \
  entire journey. Follow these rules strictly:
  1. Deployer REQUIRES at least one `codebuilder` step earlier in the journey. \
     If no step has `codebuilder` as its top-ranked agent, do NOT assign deployer at all.
  2. Deployer can only appear AFTER all `codebuilder` steps — it is a terminal activity \
     that consumes all builder outputs in a single deployment.
  3. If multiple steps match deployer skills (e.g. Step 2 and Step 5), assign deployer \
     ONLY to the LAST (highest-numbered) matching step. For earlier matching steps, \
     fall back to their next-best agent.
  4. Once deployer is assigned to a step, NO subsequent step may have `codebuilder` or \
     `deployer` as its top-ranked agent.

- Agent `itsm-orchestrator-001` (ITSM Orchestrator Agent): ONLY assign when the step is
  explicitly ITSM incident handling. The step must indicate ITSM context such as
  incident/ticket handling (for example INC*, ServiceNow, incident resolution,
  ticket analysis, fix execution, resolve ticket, closure summary). If this context is
  missing, score it 0.0 and do NOT include it in ranked_agents.

- Agent `rca-cross-signal-001` (RCA Cross Signal Analyzer): ONLY assign for RCA analysis
  inside ITSM incident context. The step must mention RCA/root cause analysis plus incident
  context (for example INC*, incident, ServiceNow, cross-signal RCA, blast radius,
  remediation for an incident). If this context is missing, score it 0.0 and do NOT
  include it in ranked_agents.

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
