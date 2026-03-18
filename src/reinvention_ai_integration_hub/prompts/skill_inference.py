"""Skill inference prompt template for hybrid LLM+A2A agent matching."""

SKILL_INFERENCE_PROMPT = (
    "You are an expert workflow analyst. For each workflow step, identify the specific skills "
    "needed to complete that step.\n\n"
    "Available skills in agent registry:\n{skills}\n\n"
    "Workflow steps:\n{steps}\n\n"
    "For each step, identify 1-3 key skills required. PREFER using skill IDs from the available skills list above "
    "when they match the step requirements. If no available skill fits, you may generate new skill identifiers "
    "using lowercase with hyphens (e.g., 'regulatory-compliance', 'clinical-trial-design').\n\n"
    "Respond ONLY with a JSON object mapping each step number (use the exact step number as shown) "
    "to a list of skill identifiers:\n"
    '{{"Step: 1": ["skill-id-1", "skill-id-2"], "Step: 2": ["skill-id-3"], ...}}\n\n'
    "IMPORTANT:\n"
    "- Respond with ONLY the JSON object — no explanation, no prose, no markdown fences\n"
    "- Use the EXACT step numbers from the workflow steps above (e.g., 'Step: 1', not '1')\n"
    "- Prioritize using existing skill IDs from the available skills list\n"
    "- Only generate new skill names if available skills don't cover the step requirements\n"
    "- Keep skill names concise and descriptive (2-3 words max)\n"
    "- Focus on the core technical/functional skills required"
)
