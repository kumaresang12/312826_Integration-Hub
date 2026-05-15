"""
Claude Agent Skills Loader
Loads and manages Claude Agent Skills from markdown documents
Following Anthropic's Agent Skills pattern: https://platform.claude.com/docs/en/agents-and-tools/agent-skills/overview
"""

import logging
import os
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)


class ClaudeSkillLoader:
    """Loads Claude Agent Skills from markdown documents"""

    # Cache stores (content, mtime_ns) tuples so we can detect on-disk
    # edits and reload automatically without requiring a server restart.
    _skills_cache: dict = {}

    @classmethod
    def load_skill(cls, skill_name: str, skills_dir: Optional[str] = None) -> str:
        """
        Load a Claude Agent Skill from a markdown file

        Args:
            skill_name: Name of the skill file (without .md extension)
            skills_dir: Optional directory path. If None, uses default skills/ directory

        Returns:
            The skill content as a string

        Raises:
            FileNotFoundError: If the skill file doesn't exist
        """
        # Determine skills directory
        if skills_dir is None:
            # Default to skills/ directory at project root
            current_file = Path(__file__).resolve()
            # Current file: src/reinvention_ai_integration_hub/helpers/claude_skill_loader.py
            # parents[0] = helpers/, parents[1] = reinvention_ai_integration_hub/,
            # parents[2] = src/, parents[3] = integration-hub (project root)
            project_root = current_file.parents[3]  # Go up to integration-hub root
            skills_dir = project_root / "skills"
        else:
            skills_dir = Path(skills_dir)

        # Build skill file path
        skill_file = skills_dir / f"{skill_name}.md"

        if not skill_file.exists():
            raise FileNotFoundError(
                f"Skill file not found: {skill_file}\n"
                f"Available skills in {skills_dir}: {list(skills_dir.glob('*.md'))}"
            )

        # Check cache, but invalidate if the file has been edited on disk.
        # This enables hot-reloading of skill prompts during development
        # without restarting the FastAPI server.
        try:
            current_mtime = skill_file.stat().st_mtime_ns
        except OSError:
            current_mtime = None

        cached = cls._skills_cache.get(skill_name)
        if cached is not None and current_mtime is not None:
            cached_content, cached_mtime = cached
            if cached_mtime == current_mtime:
                logger.info(f"🧩 Loading skill '{skill_name}' from cache")
                return cached_content
            logger.info(
                f"Skill '{skill_name}' changed on disk (mtime mismatch) — reloading"
            )

        # Load skill content
        logger.info(f"🧩 Loading Claude Agent Skill from: {skill_file}")
        with open(skill_file, 'r', encoding='utf-8') as f:
            skill_content = f.read()

        # Cache the skill with its mtime
        cls._skills_cache[skill_name] = (skill_content, current_mtime)

        logger.info(f"🧩 Skill '{skill_name}' loaded successfully - {len(skill_content)} characters")
        return skill_content
    
    @classmethod
    def clear_cache(cls):
        """Clear the skills cache - useful for testing or hot-reloading"""
        cls._skills_cache.clear()
        logger.info("Skills cache cleared")
    
    @classmethod
    def list_available_skills(cls, skills_dir: Optional[str] = None) -> list[str]:
        """
        List all available skill files
        
        Args:
            skills_dir: Optional directory path. If None, uses default skills/ directory
            
        Returns:
            List of skill names (without .md extension)
        """
        if skills_dir is None:
            current_file = Path(__file__).resolve()
            project_root = current_file.parents[3]  # Go up to integration-hub root
            skills_dir = project_root / "skills"
        else:
            skills_dir = Path(skills_dir)
        
        if not skills_dir.exists():
            logger.warning(f"Skills directory not found: {skills_dir}")
            return []
        
        skill_files = list(skills_dir.glob('*.md'))
        skills = [f.stem for f in skill_files]
        
        logger.info(f"Found {len(skills)} skills: {skills}")
        return skills


# TODO - Market Research UMP - Demo (Not product due to scripted flow)
# Module-level function to get the skill set from environment
def get_skill_set() -> str:
    """
    Get the SKILL_SET from environment variable.
    
    Returns:
        The skill set name (e.g., "ump") or empty string for default skills
    """
    return os.environ.get("SKILL_SET", "").lower().strip()


# Module-level function for convenience
def load_journey_builder_skill(mode: str = "conversational") -> str:
    """
    Convenience function to load the Journey Builder skill
    
    Args:
        mode: Journey Builder mode - "conversational" (default) or "form"
              - "conversational": Uses journey_builder.md (natural Q&A)
              - "form": Uses journey_builder_form.md (metadata forms)
    
    Returns:
        The skill content as a string
        
    Note:
        The SKILL_SET environment variable controls which skill variant to load:
        - SKILL_SET="" or unset: loads journey_builder.md / journey_builder_form.md
        - SKILL_SET="ump": loads ump_journey_builder.md / ump_journey_builder_form.md
    """
    skill_set = get_skill_set()
    
    if mode == "form":
        base_skill_name = 'journey_builder_form'
    else:
        base_skill_name = 'journey_builder'
    
    # Apply skill set prefix if specified
    if skill_set:
        skill_name = f'{skill_set}_{base_skill_name}'
        # Check if the prefixed skill exists, fallback to base if not
        try:
            logger.info(f"🧩 Loading Journey Builder skill with SKILL_SET='{skill_set}': {skill_name}.md")
            return ClaudeSkillLoader.load_skill(skill_name)
        except FileNotFoundError:
            logger.warning(
                f"Skill file '{skill_name}.md' not found for SKILL_SET='{skill_set}', "
                f"falling back to '{base_skill_name}.md'"
            )
            skill_name = base_skill_name
    else:
        skill_name = base_skill_name
    
    logger.info(f"🧩 Loading Journey Builder skill in '{mode}' mode: {skill_name}.md")
    return ClaudeSkillLoader.load_skill(skill_name)


def load_workflow_ask_mode_skill() -> str:
    """Load the Workflow Ask Mode skill (``workflow_ask_mode.md``).

    Used when ``workflow_ask_mode=True`` in a chat completion request.
    The skill instructs the LLM to answer questions about an executed
    workflow using the injected WORKFLOW EXECUTION CONTEXT block.

    Returns:
        The skill content as a string.
    """
    logger.info("🧩 Loading Workflow Ask Mode skill: workflow_ask_mode.md")
    return ClaudeSkillLoader.load_skill("workflow_ask_mode")


def load_ask_mode_skill() -> str:
    """Load the Ask Mode skill (``ask_mode.md``).

    Ask mode uses a single universal skill regardless of SKILL_SET.
    Agent mode handles SKILL_SET-based routing; ask mode is always
    ``ask_mode.md``.

    Returns:
        The skill content as a string.
    """
    logger.info("🧩 Loading Ask Mode skill: ask_mode.md")
    return ClaudeSkillLoader.load_skill("ask_mode")
