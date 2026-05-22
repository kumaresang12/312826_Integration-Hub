"""
Claude Agent Skills Loader
Loads and manages Claude Agent Skills from markdown documents
Following Anthropic's Agent Skills pattern: https://platform.claude.com/docs/en/agents-and-tools/agent-skills/overview
"""

import logging
import os
import re
from pathlib import Path
from typing import Any, Optional

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# YAML front-matter parser (mini, in-house — no pyyaml dependency)
#
# Supports a flat front-matter block of the form:
#
#     ---
#     name: financial_analyzer
#     description: One or two sentences.
#     triggers: [forecast, revenue, p&l]
#     ---
#
# Only top-level ``key: value`` pairs and ``key: [item1, item2]`` arrays are
# recognised — no nested maps, no anchors. We DO support **multi-line
# continuation** for both scalar values and flow-style lists, so editors
# (and humans) that auto-wrap long lines do not silently break the
# front-matter. Examples that all parse equivalently:
#
#     description: A short summary.
#
#     description: A short summary that
#         wrapped across two lines.
#
#     triggers: [a, b, c]
#
#     triggers: [a, b,
#         c, d,
#         e]
#
# A new key starts a new value. A line that does not start a new ``key:``
# token (and is not blank/comment) is treated as a continuation of the
# previous value — its content is appended with a single space.
# ---------------------------------------------------------------------------

_FRONT_MATTER_RE = re.compile(
    r"\A---\s*\r?\n(?P<body>.*?)\r?\n---\s*\r?\n?(?P<rest>.*)\Z",
    re.DOTALL,
)

# A line starts a NEW key when it matches ``token:`` at the start (after
# optional whitespace). The token must be a valid identifier-ish key —
# letters, digits, underscores or hyphens. Anything else (prose containing
# a colon mid-sentence, e.g. ``"such as: a, b"``) is treated as a
# continuation of the prior value.
_KEY_LINE_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_\-]*:\s*")


def _fold_continuations(raw_block: str) -> list[str]:
    """Collapse continuation lines into their preceding key.

    Returns a list of logical lines, each of which is either:
      - blank / a comment line, or
      - exactly one ``key: value`` line with the full value (lists already
        balanced on the single returned line).
    """
    folded: list[str] = []
    buffer: Optional[str] = None
    open_brackets = 0

    for raw_line in raw_block.splitlines():
        stripped = raw_line.strip()

        # Blank or comment: terminate any open buffer and pass through.
        if not stripped or stripped.startswith("#"):
            if buffer is not None:
                folded.append(buffer)
                buffer = None
                open_brackets = 0
            folded.append(raw_line)
            continue

        starts_new_key = bool(_KEY_LINE_RE.match(stripped))
        # Only treat as a new key when no list is currently open — a new
        # ``key:`` token appearing inside an unbalanced ``[ ... ]`` block
        # is almost certainly a string value that happens to contain a
        # colon, not a real new key.
        if starts_new_key and open_brackets == 0:
            if buffer is not None:
                folded.append(buffer)
            buffer = raw_line
            # Track open brackets in this value so subsequent continuation
            # lines inside an unbalanced ``[ ... ]`` get folded.
            value = stripped.split(":", 1)[1].strip()
            open_brackets = value.count("[") - value.count("]")
        else:
            # Continuation: append to current buffer with a single space.
            if buffer is None:
                # No key to attach this to — pass through unchanged so the
                # downstream parser still logs it as malformed.
                folded.append(raw_line)
            else:
                buffer = buffer.rstrip() + " " + stripped
                open_brackets += stripped.count("[") - stripped.count("]")
                if open_brackets < 0:
                    open_brackets = 0

    if buffer is not None:
        folded.append(buffer)

    return folded


def parse_front_matter(text: str) -> tuple[dict[str, Any], str]:
    """Split a markdown document into (front-matter dict, body string).

    Returns ``({}, original_text)`` when no front-matter block is present.
    Never raises — malformed front-matter is logged and treated as empty
    metadata so a typo in one subskill cannot break the whole pipeline.

    Tolerates multi-line continuations: a long ``description:`` or
    ``triggers: [...]`` wrapped across several lines is folded back into
    a single logical line before per-key parsing runs.
    """
    if not text:
        return {}, ""

    match = _FRONT_MATTER_RE.match(text)
    if not match:
        return {}, text

    raw_block = match.group("body")
    rest = match.group("rest") or ""

    meta: dict[str, Any] = {}
    for line in _fold_continuations(raw_block):
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if ":" not in stripped:
            logger.debug(
                "[front-matter] Ignoring malformed line (no colon): %r", stripped
            )
            continue
        key, _, value = stripped.partition(":")
        key = key.strip()
        value = value.strip()
        if not key:
            continue

        # ``key: [a, b, c]`` → list[str]
        if value.startswith("[") and value.endswith("]"):
            inner = value[1:-1]
            items = [
                item.strip().strip("'\"")
                for item in inner.split(",")
                if item.strip()
            ]
            meta[key] = items
        else:
            meta[key] = value.strip("'\"")

    return meta, rest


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
    
    # ------------------------------------------------------------------
    # Subskill loading (skills/subskills/*.md)
    # ------------------------------------------------------------------

    # Independent cache so subskill mtime tracking doesn't interfere
    # with the main skills cache.
    _subskills_cache: dict = {}

    @classmethod
    def load_subskill(
        cls, subskill_name: str, subskills_dir: Optional[str] = None
    ) -> str:
        """Load a dynamic subskill body from ``skills/subskills/<name>.md``.

        Subskills are designed to be composed INSIDE the unified base
        ask-mode skill (``ask_mode.md``).  This method returns just the
        markdown body — the YAML front-matter block at the top of the file
        (if present) is stripped so the caller can splice the body directly
        into the system prompt without re-exposing the file's own metadata.

        Args:
            subskill_name: Subskill file stem, e.g. ``"financial_analyzer"``.
            subskills_dir: Optional directory path. Defaults to
                ``<project>/skills/subskills/``.

        Returns:
            The subskill body (front-matter stripped) as a string.

        Raises:
            FileNotFoundError: If the subskill file does not exist.
        """
        if subskills_dir is None:
            current_file = Path(__file__).resolve()
            project_root = current_file.parents[3]
            subskills_dir = project_root / "skills" / "subskills"
        else:
            subskills_dir = Path(subskills_dir)

        subskill_file = subskills_dir / f"{subskill_name}.md"

        if not subskill_file.exists():
            raise FileNotFoundError(
                f"Subskill file not found: {subskill_file}\n"
                f"Available subskills in {subskills_dir}: "
                f"{[f.stem for f in subskills_dir.glob('*.md') if not f.stem.startswith('_')]}"
            )

        try:
            current_mtime = subskill_file.stat().st_mtime_ns
        except OSError:
            current_mtime = None

        cached = cls._subskills_cache.get(subskill_name)
        if cached is not None and current_mtime is not None:
            cached_body, cached_mtime = cached
            if cached_mtime == current_mtime:
                logger.debug(
                    f"🧩 Loading subskill '{subskill_name}' from cache"
                )
                return cached_body
            logger.info(
                f"Subskill '{subskill_name}' changed on disk (mtime mismatch) — reloading"
            )

        logger.info(f"🧩 Loading subskill from: {subskill_file}")
        with open(subskill_file, "r", encoding="utf-8") as f:
            raw_content = f.read()

        _, body = parse_front_matter(raw_content)
        cls._subskills_cache[subskill_name] = (body, current_mtime)

        logger.info(
            f"🧩 Subskill '{subskill_name}' loaded - {len(body)} characters (body only)"
        )
        return body

    @classmethod
    def list_available_subskills(
        cls, subskills_dir: Optional[str] = None
    ) -> list[str]:
        """List all subskill files in ``skills/subskills/`` (excluding
        infrastructure files whose names start with ``_``).
        """
        if subskills_dir is None:
            current_file = Path(__file__).resolve()
            project_root = current_file.parents[3]
            subskills_dir = project_root / "skills" / "subskills"
        else:
            subskills_dir = Path(subskills_dir)

        if not subskills_dir.exists():
            return []

        return sorted(
            f.stem
            for f in subskills_dir.glob("*.md")
            if not f.stem.startswith("_")
        )

    @classmethod
    def clear_cache(cls):
        """Clear the skills cache - useful for testing or hot-reloading"""
        cls._skills_cache.clear()
        cls._subskills_cache.clear()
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
