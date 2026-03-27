"""
Prompts module for Integration Hub.

This module provides access to system prompts and skills.
The prompts are now loaded dynamically from the skills.md file
using the SkillsLoader (Single Source of Truth pattern).
"""

# Note: The discovery_system_prompt module has been replaced by the
# skills_loader in the core module. For backward compatibility,
# import from core.skills_loader instead:
#
#   from core.skills_loader import get_discovery_system_prompt
#

from .agent_ranking import AGENT_RANKING_PROMPT
from .journey_synthesizer import JOURNEY_SYNTHESIZER_PROMPT
from .skill_inference import SKILL_INFERENCE_PROMPT
from .summarization import SUMMARIZATION_PROMPT

__all__ = [
    "AGENT_RANKING_PROMPT",
    "JOURNEY_SYNTHESIZER_PROMPT",
    "SKILL_INFERENCE_PROMPT",
    "SUMMARIZATION_PROMPT",
]
