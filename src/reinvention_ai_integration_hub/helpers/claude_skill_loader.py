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
    
    _skills_cache = {}  # Cache skills to avoid repeated file I/O
    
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
        # Check cache first
        if skill_name in cls._skills_cache:
            logger.info(f"Loading skill '{skill_name}' from cache")
            return cls._skills_cache[skill_name]
        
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
        
        # Load skill content
        logger.info(f"Loading Claude Agent Skill from: {skill_file}")
        with open(skill_file, 'r', encoding='utf-8') as f:
            skill_content = f.read()
        
        # Cache the skill
        cls._skills_cache[skill_name] = skill_content
        
        logger.info(f"Skill '{skill_name}' loaded successfully - {len(skill_content)} characters")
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
    """
    if mode == "form":
        skill_name = 'journey_builder_form'
    else:
        skill_name = 'journey_builder'
    
    logger.info(f"Loading Journey Builder skill in '{mode}' mode: {skill_name}.md")
    return ClaudeSkillLoader.load_skill(skill_name)
