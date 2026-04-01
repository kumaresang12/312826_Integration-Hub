"""
MCP Tool Matcher — Lightweight edition for market-research use cases
=====================================================================

TODO - Market Research UMP - Demo (Not product due to scripted flow)

For market-research demo use cases only.

Pins exactly two tools for market-research plans:
  - **First step** → ``tavily_search`` (from umaptavily)
  - **Last step**  → ``creative-brief`` (from umapskills)

All other steps and all non-market-research use cases (Method 1 MCP,
standard LLM journeys) skip tool matching entirely → agent execution.
"""

import logging
from typing import Any

logger = logging.getLogger(__name__)

# Exact tool names as registered in the MCP servers
_TAVILY_SEARCH_TOOL = "tavily_search"       # umaptavily
_CREATIVE_BRIEF_TOOL = "creative-brief"     # umapskills (hyphen, not underscore)

# Keywords in LLM plan content / step names that indicate a market-research flow.
_MARKET_RESEARCH_SIGNALS: set[str] = {
    "market research", "market analysis", "industry analysis",
    "industry landscape", "competitive analysis", "new venture",
    "new launch", "product launch", "film production",
    "market entry", "market opportunity", "sector analysis",
}

# First-step keywords that trigger the tavily_search pin.
_FIRST_STEP_KEYWORDS: set[str] = {
    "research", "analysis", "landscape", "market", "industry",
    "competitive", "survey", "study", "trends", "opportunity",
}

# Last-step keywords that trigger the creative-brief pin.
# The LLM is instructed to always name the last step "Creative Brief ..."
# for market-research plans, so "creative" or "brief" is sufficient.
_LAST_STEP_KEYWORDS: set[str] = {
    "creative", "brief",
}


class MCPToolMatcher:
    """
    Lightweight tool matcher for market-research demo flows.

    * ``is_market_research_plan`` — detects if a plan is market-research.
    * ``match_first_step`` — returns ``tavily_search`` for research steps.
    * ``match_last_step``  — returns ``creative-brief`` for launch steps.
    * ``match_step``       — always returns ``None`` (middle steps → agent).
    * ``build_tool_arguments`` — constructs call arguments for execution.
    """

    def __init__(self, tenant_config=None):
        self.tenant_config = tenant_config

    @staticmethod
    def is_market_research_plan(content: str, steps: list[dict] | None = None) -> bool:
        """
        Detect whether the LLM-generated plan is a market-research use case.

        Returns ``False`` for Method 1 MCP and standard LLM journey flows.
        """
        text = content.lower()
        logger.info(f"[MCPToolMatcher] Checking content (len={len(text)}) for market-research signals")
        if any(signal in text for signal in _MARKET_RESEARCH_SIGNALS):
            logger.info("[MCPToolMatcher] Detected market-research plan from content")
            return True

        if steps:
            # TODO - Market Research UMP - Demo: Enhanced logging for refined journey detection
            # Build combined text from step names and descriptions
            combined = " ".join(
                f"{s.get('Step Name', '')} {s.get('Description', '')}"
                for s in steps
            ).lower()
            logger.info(f"[MCPToolMatcher] Steps combined text (first 300 chars): {combined[:300]}...")
            
            # Check for market-research signals
            matched_signals = [sig for sig in _MARKET_RESEARCH_SIGNALS if sig in combined]
            if matched_signals:
                logger.info(f"[MCPToolMatcher] Detected market-research plan from step data, matched: {matched_signals}")
                return True
            else:
                logger.info(f"[MCPToolMatcher] No market-research signals found in steps")

        logger.info("[MCPToolMatcher] NOT a market-research plan - no signals matched")
        return False

    def match_step(
        self,
        step_name: str,
        step_description: str | None = None,
    ) -> str | None:
        """Middle steps never match a tool — always returns None."""
        return None

    def match_first_step(
        self,
        step_name: str,
        step_description: str | None = None,
    ) -> str | None:
        """
        Pin the first step to ``tavily_search`` when it contains
        research / analysis / market keywords.

        Returns:
            ``"tavily_search"`` if matched, else ``None``.
        """
        text = f"{step_name} {step_description or ''}".lower()
        if any(kw in text for kw in _FIRST_STEP_KEYWORDS):
            logger.info(
                f"[MCPToolMatcher] PINNED first step '{step_name}' -> '{_TAVILY_SEARCH_TOOL}'"
            )
            return _TAVILY_SEARCH_TOOL

        logger.info(
            f"[MCPToolMatcher] First step '{step_name}' did not match research keywords — "
            "no tool assigned"
        )
        return None

    def match_last_step(
        self,
        step_name: str,
        step_description: str | None = None,
    ) -> str:
        """
        Always pin the last step to ``creative-brief`` for market-research plans.

        This is called only when ``is_market_research_plan`` already returned
        True, so no keyword check is needed — the last step is unconditionally
        routed to creative-brief regardless of its name.
        """
        logger.info(
            f"[MCPToolMatcher] PINNED last step '{step_name}' -> '{_CREATIVE_BRIEF_TOOL}'"
        )
        return _CREATIVE_BRIEF_TOOL

    @staticmethod
    def build_tool_arguments(
        tool_name: str,
        step_description: str,
        previous_results: list | None = None,
        tool_schema: dict | None = None,
    ) -> dict[str, Any]:
        """
        Build tool-call arguments with tool-specific defaults.

        * ``tavily_search`` — adds ``search_depth``, ``include_raw_content``
          for richer results.
        * ``creative-brief`` — builds a clean ``task`` with markdown context
          extracted from previous step outputs.
        * Other tools — inspects schema for primary string param.
        """
        if tool_name == _TAVILY_SEARCH_TOOL:
            return {
                "query": step_description,
                "search_depth": "advanced",
            }

        prev_context = _extract_md_context(previous_results)

        if tool_name == _CREATIVE_BRIEF_TOOL:
            task = step_description
            if prev_context:
                task = f"{step_description}\n\nResearch & context from previous steps:\n{prev_context}"
            return {"task": task}

        primary_param = _find_primary_param(tool_schema)
        if primary_param:
            value = step_description
            if prev_context and primary_param in ("task", "prompt", "query", "input", "text"):
                value = f"{step_description}\n\nContext from previous steps:\n{prev_context}"
            return {primary_param: value}

        enriched = step_description
        if prev_context:
            enriched = f"{step_description}\n\nContext from previous steps:\n{prev_context}"
        return {"query": enriched}


# ======================================================================
# Internal helpers
# ======================================================================

def _extract_md_from_output(raw: str) -> str:
    """
    Extract clean markdown from a step output string.

    Agent outputs may be JSON envelopes like ``{"html_content": "...", "md_content": "..."}``.
    This extracts ``md_content`` (preferred) or ``html_content``, falling back to
    the raw string if it's not JSON.
    """
    import json as _json
    if not raw:
        return ""
    try:
        parsed = _json.loads(raw)
        if isinstance(parsed, dict):
            return parsed.get("md_content") or parsed.get("html_content") or raw
    except (ValueError, TypeError):
        pass
    return raw


def _extract_md_context(previous_results: list | None) -> str:
    """Build a clean markdown context string from the last few step outputs."""
    if not previous_results:
        return ""
    snippets = []
    for pr in previous_results[-3:]:
        raw = getattr(pr, "output", None) or ""
        md = _extract_md_from_output(raw)
        if md:
            snippets.append(md[:800])
    return "\n\n---\n\n".join(snippets) if snippets else ""


def _find_primary_param(schema: dict | None) -> str | None:
    """
    Inspect a tool's ``parameters`` JSON Schema and return the name
    of the most likely primary string parameter.
    """
    if not schema:
        return None

    props = schema.get("properties", {})
    required = set(schema.get("required", []))

    for name in required:
        prop = props.get(name, {})
        if prop.get("type") == "string":
            return name

    for name, prop in props.items():
        if prop.get("type") == "string":
            return name

    return None
