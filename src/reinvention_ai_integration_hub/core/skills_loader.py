"""
Skills Loader for Integration Hub

This module provides dynamic loading of skills from the skills.md file.
Skills are marked with <!-- SKILL: skill_name --> comment markers and
can be loaded individually or all at once.

This replaces the static discovery_system_prompt.py with a more flexible,
maintainable Single Source of Truth (SSOT) pattern.

TODO - Market Research UMP - Demo (Not product due to scripted flow)
The SKILL_SET environment variable controls which skills file to load:
- SKILL_SET="" or unset: loads skills/skills.md
- SKILL_SET="ump": loads skills/ump_skills.md (if exists, else falls back)
"""

import logging
import os
import re
from pathlib import Path

logger = logging.getLogger(__name__)


# TODO - Market Research UMP - Demo (Not product due to scripted flow)
def get_skill_set() -> str:
    """
    Get the SKILL_SET from environment variable.
    
    Returns:
        The skill set name (e.g., "ump") or empty string for default skills
    """
    return os.environ.get("SKILL_SET", "").lower().strip()


class SkillsLoader:
    """
    Dynamically loads and parses skills from the skills.md file.

    Each skill is delimited by <!-- SKILL: skill_name --> markers.
    The content between markers (or from marker to next marker) becomes
    that skill's prompt content.
    
    The SKILL_SET environment variable controls which skills file to load:
    - SKILL_SET="" or unset: loads skills/skills.md
    - SKILL_SET="ump": loads skills/ump_skills.md (if exists, else falls back)
    """

    def __init__(self, skills_file_path: Path | None = None):
        """
        Initialize the SkillsLoader.

        Args:
            skills_file_path: Optional path to skills.md file.
                             If None, uses default location relative to this file,
                             considering the SKILL_SET environment variable.
        """
        if skills_file_path is None:
            # Default: skills/skills.md relative to the project root
            # Current file: src/reinvention_ai_integration_hub/core/skills_loader.py
            # parent = core/, parent.parent = reinvention_ai_integration_hub/,
            # parent.parent.parent = src/, parent.parent.parent.parent = integration-hub (project root)
            current_file = Path(__file__)
            project_root = current_file.parent.parent.parent.parent
            skills_dir = project_root / "skills"
            
            # Check SKILL_SET environment variable
            skill_set = get_skill_set()
            if skill_set:
                # Try skill-set-prefixed file first (e.g., ump_skills.md)
                prefixed_skills_file = skills_dir / f"{skill_set}_skills.md"
                if prefixed_skills_file.exists():
                    skills_file_path = prefixed_skills_file
                    logger.info(f"Using SKILL_SET='{skill_set}' skills file: {skills_file_path}")
                else:
                    # Fall back to default skills.md
                    skills_file_path = skills_dir / "skills.md"
                    logger.warning(
                        f"Skills file '{prefixed_skills_file}' not found for SKILL_SET='{skill_set}', "
                        f"falling back to '{skills_file_path}'"
                    )
            else:
                skills_file_path = skills_dir / "skills.md"

        self.skills_file_path = Path(skills_file_path)
        self._skills_cache: dict[str, str] | None = None

        if not self.skills_file_path.exists():
            logger.warning(
                f"Skills file not found at {self.skills_file_path}. "
                "Skills loading will fail until file is created."
            )

    def _parse_skills_file(self) -> dict[str, str]:
        """
        Parse the skills.md file and extract all skills.

        Returns:
            Dictionary mapping skill names to their content
        """
        if not self.skills_file_path.exists():
            logger.error(f"Skills file not found: {self.skills_file_path}")
            return {}

        try:
            with self.skills_file_path.open(encoding="utf-8") as f:
                content = f.read()
        except Exception as e:
            logger.error(f"Error reading skills file: {e}")
            return {}

        # Regular expression to find skill markers
        # Pattern: <!-- SKILL: skill_name -->
        skill_pattern = r"<!--\s*SKILL:\s*(\w+)\s*-->"

        # Find all skill markers and their positions
        matches = list(re.finditer(skill_pattern, content))

        if not matches:
            logger.warning("No skill markers found in skills.md file")
            return {}

        skills = {}

        for i, match in enumerate(matches):
            skill_name = match.group(1)
            start_pos = match.end()

            # Determine end position (next marker or end of file)
            end_pos = matches[i + 1].start() if i + 1 < len(matches) else len(content)

            # Extract skill content
            skill_content = content[start_pos:end_pos].strip()

            # Remove the trailing horizontal rule if present
            skill_content = re.sub(r"\n---\s*$", "", skill_content)

            skills[skill_name] = skill_content
            logger.debug(f"Loaded skill: {skill_name} ({len(skill_content)} chars)")

        logger.info(f"Successfully loaded {len(skills)} skills from {self.skills_file_path}")
        return skills

    def load_all_skills(self, force_reload: bool = False) -> dict[str, str]:
        """
        Load all skills from the skills file.

        Args:
            force_reload: If True, bypass cache and reload from file

        Returns:
            Dictionary mapping skill names to their content
        """
        if self._skills_cache is None or force_reload:
            self._skills_cache = self._parse_skills_file()

        return self._skills_cache

    def load_skill(self, skill_name: str, force_reload: bool = False) -> str | None:
        """
        Load a specific skill by name.

        Args:
            skill_name: The name of the skill to load
            force_reload: If True, bypass cache and reload from file

        Returns:
            The skill content, or None if skill not found
        """
        skills = self.load_all_skills(force_reload=force_reload)

        if skill_name not in skills:
            logger.warning(f"Skill '{skill_name}' not found in skills file")
            return None

        return skills[skill_name]

    def get_available_skills(self) -> list[str]:
        """
        Get list of all available skill names.

        Returns:
            List of skill names
        """
        skills = self.load_all_skills()
        return list(skills.keys())

    def get_combined_skills(
        self, skill_names: list[str] | None = None, separator: str = "\n\n---\n\n"
    ) -> str:
        """
        Get multiple skills combined into a single prompt.

        Args:
            skill_names: List of skill names to combine. If None, combines all skills.
            separator: String to use between skills

        Returns:
            Combined skill content
        """
        skills = self.load_all_skills()

        if skill_names is None:
            skill_names = list(skills.keys())

        combined_parts = []
        for skill_name in skill_names:
            if skill_name in skills:
                combined_parts.append(skills[skill_name])
            else:
                logger.warning(f"Skill '{skill_name}' not found, skipping")

        return separator.join(combined_parts)


# =============================================================================
# HELPER FUNCTIONS FOR BACKWARD COMPATIBILITY
# =============================================================================

# Global instance for convenience
_default_loader: SkillsLoader | None = None


def get_skills_loader() -> SkillsLoader:
    """
    Get the default skills loader instance (singleton pattern).

    Returns:
        SkillsLoader instance
    """
    global _default_loader
    if _default_loader is None:
        _default_loader = SkillsLoader()
    return _default_loader


def get_discovery_system_prompt(
    additional_context: str | None = None, custom_tools: list | None = None
) -> str:
    """
    Get the discovery conversation system prompt.

    This function maintains backward compatibility with the previous
    discovery_system_prompt.py module.

    Args:
        additional_context: Optional additional context to append
        custom_tools: Optional list of custom tool definitions (not used currently)

    Returns:
        The discovery system prompt string
    """
    loader = get_skills_loader()
    prompt = loader.load_skill("discovery_conversation")

    if prompt is None:
        logger.error("Failed to load discovery_conversation skill")
        return ""

    # Add custom tools if provided
    if custom_tools:
        tools_section = "\n\n### ADDITIONAL TOOLS\n"
        for tool in custom_tools:
            tools_section += f"\n#### {tool.get('name', 'Unknown Tool')}\n"
            tools_section += f"**Description:** {tool.get('description', 'No description')}\n"
            if "when_to_use" in tool:
                tools_section += f"**When to use:** {tool['when_to_use']}\n"
        prompt += tools_section

    # Add additional context if provided
    if additional_context:
        prompt += f"\n\n### ADDITIONAL CONTEXT\n{additional_context}"

    return prompt


def get_journey_builder_prompt() -> str:
    """
    Get the journey builder system prompt.

    Returns:
        The journey builder prompt string
    """
    loader = get_skills_loader()
    prompt = loader.load_skill("journey_builder")

    if prompt is None:
        logger.error("Failed to load journey_builder skill")
        return ""

    return prompt


def get_all_skills_combined() -> str:
    """
    Get all skills combined into a single prompt.
    Useful for providing complete context to the LLM.

    Returns:
        Combined skills content
    """
    loader = get_skills_loader()
    return loader.get_combined_skills()
