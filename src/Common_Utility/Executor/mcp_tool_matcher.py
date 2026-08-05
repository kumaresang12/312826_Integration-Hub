"""
MCP Tool Matcher
================

Contains two independent matchers:

1. ``MCPToolMatcher`` (market-research demo, keeps existing behaviour)
   TODO - Market Research UMP - Demo (Not product due to scripted flow)
   Pins exactly two tools for market-research plans:
     - First step  → ``tavily_search`` (from umaptavily)
     - Last step   → ``creative-brief`` (from umapskills)
   All other steps and all non-market-research use cases skip tool
   matching entirely → agent execution.

2. ``DynamicMCPToolMatcher`` (generic, production-ready)
   Fetches all registered MCP tools from LiteLLM at runtime and uses an
   LLM to match each step's name + description against available tool
   descriptions. Works for any plan type and any set of registered tools.
   Compatible with the existing toolMetadata execution pipeline.
"""

import json as _json
import logging
import os
import re as _re
from typing import Any

logger = logging.getLogger(__name__)

# Exact tool names as registered in the MCP servers
_TAVILY_SEARCH_TOOL = "tavily_search"  # umaptavily
_CREATIVE_BRIEF_TOOL = "creative-brief"  # umapskills (hyphen, not underscore)

# Keywords in LLM plan content / step names that indicate a market-research flow.
_MARKET_RESEARCH_SIGNALS: set[str] = {
    "market research",
    "market analysis",
    "industry analysis",
    "industry landscape",
    "competitive analysis",
    "new venture",
    "new launch",
    "product launch",
    "film production",
    "market entry",
    "market opportunity",
    "sector analysis",
}

# First-step keywords that trigger the tavily_search pin.
_FIRST_STEP_KEYWORDS: set[str] = {
    "research",
    "analysis",
    "landscape",
    "market",
    "industry",
    "competitive",
    "survey",
    "study",
    "trends",
    "opportunity",
}

# Last-step keywords that trigger the creative-brief pin.
# The LLM is instructed to always name the last step "Creative Brief ..."
# for market-research plans, so "creative" or "brief" is sufficient.
_LAST_STEP_KEYWORDS: set[str] = {
    "creative",
    "brief",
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
        logger.info(
            f"[MCPToolMatcher] is_market_research_plan called — "
            f"content_len={len(text)}, steps_count={len(steps) if steps else 0}"
        )
        logger.info(f"[MCPToolMatcher] Content snippet (first 500 chars): {text[:500]}")
        logger.info(f"[MCPToolMatcher] All signals to check: {sorted(_MARKET_RESEARCH_SIGNALS)}")

        # ── Check 1: content-level scan ──
        content_matched = [sig for sig in _MARKET_RESEARCH_SIGNALS if sig in text]
        if content_matched:
            logger.info(
                f"[MCPToolMatcher] MATCH in content — signals found: {content_matched}"
            )
            return True
        logger.info("[MCPToolMatcher] No market-research signals found in content text")

        if steps:
            # TODO - Market Research UMP - Demo: Enhanced logging for refined journey detection
            # Log each step so we can see exactly what names/descriptions the LLM produced
            for idx, s in enumerate(steps, start=1):
                logger.info(
                    f"[MCPToolMatcher] Step {idx}: "
                    f"no='{s.get('Step No.', '')}' "
                    f"name='{s.get('Step Name', '')}' "
                    f"desc='{s.get('Description', '')[:120]}'"
                )

            combined = " ".join(
                f"{s.get('Step Name', '')} {s.get('Description', '')}"
                for s in steps
            ).lower()
            logger.info(
                f"[MCPToolMatcher] Steps combined text (first 500 chars): {combined[:500]}"
            )

            matched_signals = [sig for sig in _MARKET_RESEARCH_SIGNALS if sig in combined]
            if matched_signals:
                logger.info(
                    f"[MCPToolMatcher] MATCH in step data — signals found: {matched_signals}"
                )
                return True
            logger.info(
                f"[MCPToolMatcher] No market-research signals found in steps combined text"
            )

        logger.info(
            "[MCPToolMatcher] RESULT: NOT a market-research plan — no signals matched anywhere"
        )
        return False

    def match_step(
        self,
        step_name: str,
        step_description: str | None = None,
    ) -> str | None:
        """Middle steps never match a tool — always returns None."""
        logger.info(
            f"[MCPToolMatcher] match_step called for '{step_name}' — middle step, no tool assigned"
        )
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
        logger.info(
            f"[MCPToolMatcher] match_first_step — checking text: '{text[:200]}'"
        )
        logger.info(
            f"[MCPToolMatcher] match_first_step — keywords to match: {sorted(_FIRST_STEP_KEYWORDS)}"
        )
        matched_kws = [kw for kw in _FIRST_STEP_KEYWORDS if kw in text]
        if matched_kws:
            logger.info(
                f"[MCPToolMatcher] match_first_step PINNED '{step_name}' -> '{_TAVILY_SEARCH_TOOL}' "
                f"(matched keywords: {matched_kws})"
            )
            return _TAVILY_SEARCH_TOOL

        logger.info(
            f"[MCPToolMatcher] match_first_step '{step_name}' — NO keyword match found, "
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
            if prev_context and primary_param in (
                "task",
                "prompt",
                "query",
                "input",
                "text",
            ):
                value = f"{step_description}\n\nContext from previous steps:\n{prev_context}"
            return {primary_param: value}

        enriched = step_description
        if prev_context:
            enriched = (
                f"{step_description}\n\nContext from previous steps:\n{prev_context}"
            )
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
            snippets.append(md)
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


# ======================================================================
# Generic dynamic tool matcher (production-ready, works for any plan)
# ======================================================================

_DYNAMIC_MATCHING_PROMPT = (
    "You are a tool-routing assistant. Given a list of available MCP tools and a list "
    "of workflow steps, decide which tools (if any) best fit each step based on the "
    "step's name and description compared to the tool's description.\n\n"
    "Rules:\n"
    "- Only assign tools when their purpose closely matches what the step needs to DO.\n"
    "- Include dependent/supporting tools if they are needed to complete the full step flow.\n"
    "- You may assign multiple tools in a meaningful execution order (tool chain).\n"
    "- If no tools are suitable for a step, assign null.\n"
    "- Do not force a match — it is acceptable for most or all steps to have null.\n"
    "- A tool may be assigned to multiple steps if appropriate.\n"
    "- Use only tool names from the available MCP tools list.\n\n"
    "Available MCP tools:\n{tools_section}\n\n"
    "Workflow steps:\n{steps_section}\n\n"
    "Return ONLY a valid JSON object mapping each step number string to either:\n"
    "- null, or\n"
    '- an object: {{"tool_chain": ["toolA", "toolB"], "reason": "..."}}\n'
    "The first tool in tool_chain is the primary execution tool.\n"
    "Example:\n"
    "{{\n"
    '  "Step: 1": {{"tool_chain": ["tavily_search", "fetch"], "reason": "research then page retrieval"}},\n'
    '  "Step: 2": null,\n'
    '  "Step: 3": {{"tool_chain": ["creative-brief"], "reason": "final brief generation"}}\n'
    "}}\n\n"
    "Respond with JSON only — no explanation, no markdown fences."
)

_DYNAMIC_SINGLE_STEP_PROMPT = (
    "You are a tool-routing assistant. Given a list of available MCP tools and a list "
    "of workflow steps, decide which tools (if any) best fit each step based on the "
    "step's name and description compared to the tool's description.\n\n"
    "Rules:\n"
    "- Only assign tools when their purpose closely matches what the step needs to DO.\n"
    "- Include dependent/supporting tools if they are needed to complete the full step flow.\n"
    "- You may assign multiple tools in a meaningful execution order (tool chain).\n"
    "- If no tools are suitable for a step, assign null.\n"
    "- Do not force a match — it is acceptable for most or all steps to have null.\n"
    "- A tool may be assigned to multiple steps if appropriate.\n"
    "- Use only tool names from the available MCP tools list.\n\n"
    "Available MCP tools:\n{tools_section}\n\n"
    "Step Number: {step_no}\n"
    "Step Name: {step_name}\n"
    "Step Description: {step_description}\n\n"
    "Return ONLY one valid JSON object in one of these shapes:\n"
    "- null\n"
    '- {{"tool_chain": ["toolA", "toolB"], "reason": "..."}}\n'
    '- {{"tool_name": "toolA", "reason": "..."}}\n'
    "Respond with JSON only — no explanation, no markdown fences."
)


class DynamicMCPToolMatcher:
    """
    Generic dynamic tool matcher for any plan type.

    Fetches all MCP tools registered in LiteLLM at runtime, then uses an LLM
    to compare each step's name and description against the tool descriptions.
    Returns a ``toolMetadata`` mapping compatible with the existing execution
    pipeline (same ``{step_no: {"tool_name": ..., "tool_chain": [...]}}`` schema
    as the market-research demo ``tool_matches`` dict).

    Steps where no tool matches are left out of the returned dict, which causes
    them to fall through to agent or LLM-fallback execution as normal.
    """

    async def match_steps(
        self,
        steps: list[dict],
        tenant_config: Any,
    ) -> dict[str, dict]:
        """
        Dynamically match each step to the best available MCP tool.

        Args:
            steps: List of step dicts with keys ``Step No.``, ``Step Name``,
                   ``Description`` (the standard workflow payload format).
            tenant_config: TenantConfig providing LiteLLM proxy URL and API key.

        Returns:
            dict mapping step_no -> ``{"tool_name": str, "tool_chain": [str]}``.
            Empty dict when no tools are registered or the LLM call fails.
        """
        # Lazy import to avoid circular dependency at module load time
        from reinvention_ai_integration_hub.core.mcp_connector import MCPConnector
        from reinvention_ai_integration_hub.models.chat_completion import ChatCompletionRequest, ChatMessage

        connector = MCPConnector(tenant_config=tenant_config, include_mcp_tools=False)

        # ── Step 1: fetch tenant-filtered tools (uses module-level cache) ──
        tools = connector._get_tenant_tools()
        if not tools:
            logger.info(
                "[DynamicToolMatcher] No MCP tools registered — skipping dynamic matching"
            )
            return {}

        tool_names = [t["function"]["name"] for t in tools]
        logger.info(f"[DynamicToolMatcher] {len(tools)} tools available: {tool_names}")

        # Build a canonical step lookup so LLM outputs like "1", "Step 1", or
        # exact "Step: 1" can all be mapped back to the original step key.
        step_lookup: dict[str, str] = {}
        for idx, step in enumerate(steps, start=1):
            original = str(step.get("Step No.", f"Step: {idx}")).strip()
            canonical = _canonical_step_key(original)
            step_lookup[canonical] = original
            step_lookup[str(idx)] = original

        # ── Step 2: build tools section for prompt ──
        tools_section = "\n".join(
            f'- "{t["function"]["name"]}": {t["function"].get("description", "No description")}'
            for t in tools
        )

        # ── Step 3: build steps section for prompt ──
        steps_section = "\n".join(
            f'- "{s.get("Step No.", "")}": {s.get("Step Name", "")} — {s.get("Description", "")}'
            for s in steps
        )

        prompt = _DYNAMIC_MATCHING_PROMPT.format(
            tools_section=tools_section,
            steps_section=steps_section,
        )

        model = os.getenv("CHAT_MODEL", "gpt-5-mini")
        request = ChatCompletionRequest(
            model=model,
            messages=[ChatMessage(role="user", content=prompt)],
            temperature=0.0,
            max_tokens=2048,
        )

        # ── Step 4: LLM matching call ──
        try:
            response = await connector.chat_completion(request)
            content_text = ""
            if response.choices:
                choice = response.choices[0]
                if hasattr(choice, "message") and choice.message:
                    content_text = choice.message.content or ""
        except Exception as exc:
            logger.warning(f"[DynamicToolMatcher] LLM call failed: {exc}")
            return {}

        # ── Step 5: parse JSON response ──
        mapping: dict[str, Any] = {}
        try:
            cleaned = content_text.strip()
            # Handle optional markdown fence wrapping
            fence_match = _re.search(r"```(?:json)?\s*(\{[\s\S]*?\})\s*```", cleaned)
            if fence_match:
                mapping = _json.loads(fence_match.group(1))
            else:
                brace_match = _re.search(r"(\{[\s\S]*\})", cleaned)
                if brace_match:
                    mapping = _json.loads(brace_match.group(1))
                else:
                    # Some models emit array form; support it for resilience.
                    arr_match = _re.search(r"(\[[\s\S]*\])", cleaned)
                    if arr_match:
                        parsed = _json.loads(arr_match.group(1))
                        mapping = _mapping_from_array(parsed)
        except Exception as parse_exc:
            logger.warning(
                f"[DynamicToolMatcher] Failed to parse LLM response: {parse_exc}"
            )
            logger.debug(f"[DynamicToolMatcher] Raw LLM content: {content_text[:500]}")
            mapping = {}

        # ── Step 6: build tool_matches dict ──
        tool_matches: dict[str, dict] = {}
        valid_tool_names = {t["function"]["name"] for t in tools}
        for step_no, entry in mapping.items():
            normalized_chain = _normalize_dynamic_chain(entry)
            if not normalized_chain:
                logger.info(
                    f"[DynamicToolMatcher] '{step_no}' -> no tool (agent/LLM execution)"
                )
                continue

            filtered_chain = [
                name for name in normalized_chain if name in valid_tool_names
            ]
            if not filtered_chain:
                logger.info(
                    f"[DynamicToolMatcher] '{step_no}' -> ignored invalid tools {normalized_chain}"
                )
                continue

            resolved_step_no = _resolve_step_no(step_no, step_lookup)
            if not resolved_step_no:
                logger.info(
                    f"[DynamicToolMatcher] Ignoring unknown step key '{step_no}' from LLM output"
                )
                continue

            tool_matches[resolved_step_no] = {
                "tool_name": filtered_chain[0],
                "tool_chain": filtered_chain,
                "source": "dynamic-matcher",
            }
            logger.info(
                f"[DynamicToolMatcher] MATCHED '{resolved_step_no}' -> chain {filtered_chain}"
            )

        # Second pass: semantic per-step matching for unresolved steps.
        unresolved_steps = []
        for idx, step in enumerate(steps, start=1):
            step_no = str(step.get("Step No.", f"Step: {idx}")).strip()
            if step_no not in tool_matches:
                unresolved_steps.append(step)

        if unresolved_steps:
            logger.info(
                f"[DynamicToolMatcher] Running per-step semantic fallback for {len(unresolved_steps)} unmatched step(s)"
            )
            for step in unresolved_steps:
                step_match = await self._match_single_step(
                    step=step,
                    connector=connector,
                    tools=tools,
                )
                if not step_match:
                    continue
                step_no = str(step.get("Step No.", "")).strip()
                tool_matches[step_no] = step_match

        # Deterministic fallback when LLM output is empty, malformed, or still produced no usable matches.
        if not tool_matches:
            logger.info(
                "[DynamicToolMatcher] Semantic matching produced no usable mappings, applying lexical fallback"
            )
            tool_matches = _fallback_lexical_tool_match(steps, tools)

        logger.info(
            f"[DynamicToolMatcher] Complete: {len(tool_matches)}/{len(steps)} steps matched to tools"
        )
        return tool_matches

    async def _match_single_step(
        self,
        step: dict,
        connector: Any,
        tools: list[dict],
    ) -> dict[str, Any] | None:
        """Match a single step semantically using tool descriptions."""
        from reinvention_ai_integration_hub.models.chat_completion import ChatCompletionRequest, ChatMessage

        step_no = str(step.get("Step No.", "")).strip()
        step_name = str(step.get("Step Name", "")).strip()
        step_description = str(step.get("Description", "")).strip()
        if not step_name and not step_description:
            return None

        tools_section = "\n".join(
            f'- "{t["function"]["name"]}": {t["function"].get("description", "No description")}'
            for t in tools
        )
        prompt = _DYNAMIC_MATCHING_PROMPT.format(
            tools_section=tools_section,
            step_no=step_no,
            step_name=step_name,
            step_description=step_description,
        )

        request = ChatCompletionRequest(
            model=os.getenv("CHAT_MODEL", "gpt-5-mini"),
            messages=[ChatMessage(role="user", content=prompt)],
            temperature=0.0,
            max_tokens=512,
        )

        try:
            response = await connector.chat_completion(request)
            content_text = ""
            if response.choices:
                choice = response.choices[0]
                if hasattr(choice, "message") and choice.message:
                    content_text = choice.message.content or ""
        except Exception as exc:
            logger.warning(
                f"[DynamicToolMatcher] Single-step LLM call failed for {step_no}: {exc}"
            )
            return None

        entry = _parse_single_step_response(content_text)
        chain = _normalize_dynamic_chain(entry)
        if not chain:
            return None

        valid_tool_names = {t["function"]["name"] for t in tools}
        filtered_chain = [name for name in chain if name in valid_tool_names]
        if not filtered_chain:
            return None

        logger.info(
            f"[DynamicToolMatcher] Single-step matched '{step_no}' -> chain {filtered_chain}"
        )
        return {
            "tool_name": filtered_chain[0],
            "tool_chain": filtered_chain,
            "source": "dynamic-single-step",
        }


def _normalize_dynamic_chain(entry: Any) -> list[str]:
    """
    Normalize dynamic matcher response entry into an ordered tool chain.

    Supports backward-compatible shapes:
    - "tool_name"
    - ["tool_a", "tool_b"]
    - {"tool_chain": ["tool_a", "tool_b"]}
    - {"tool_name": "tool_a"}
    - null / unsupported values -> []
    """
    if entry is None:
        return []

    if isinstance(entry, str):
        value = entry.strip()
        return [value] if value else []

    if isinstance(entry, list):
        return [str(v).strip() for v in entry if str(v).strip()]

    if isinstance(entry, dict):
        chain = entry.get("tool_chain")
        if isinstance(chain, list):
            return [str(v).strip() for v in chain if str(v).strip()]
        tool_name = entry.get("tool_name") or entry.get("tool")
        if isinstance(tool_name, str) and tool_name.strip():
            return [tool_name.strip()]

    return []


def _mapping_from_array(parsed: Any) -> dict[str, Any]:
    """Convert array-form LLM output into {step_key: entry} mapping."""
    if not isinstance(parsed, list):
        return {}

    result: dict[str, Any] = {}
    for item in parsed:
        if not isinstance(item, dict):
            continue
        step_key = (
            item.get("step")
            or item.get("step_no")
            or item.get("stepNumber")
            or item.get("Step No.")
        )
        if not step_key:
            continue
        result[str(step_key)] = item
    return result


def _parse_single_step_response(content_text: str) -> Any:
    """Parse single-step matcher response across common JSON shapes."""
    cleaned = (content_text or "").strip()
    if not cleaned:
        return None

    try:
        if cleaned == "null":
            return None
        if cleaned.startswith("{"):
            return _json.loads(cleaned)
        fence_match = _re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", cleaned)
        if fence_match:
            payload = fence_match.group(1).strip()
            return None if payload == "null" else _json.loads(payload)
        brace_match = _re.search(r"(\{[\s\S]*\})", cleaned)
        if brace_match:
            return _json.loads(brace_match.group(1))
    except Exception:
        return None

    return None


def _canonical_step_key(value: str) -> str:
    """Normalize step keys so variants like 'Step 1' and 'Step: 1' match."""
    text = (value or "").strip().lower()
    num_match = _re.search(r"(\d+)", text)
    if num_match:
        return f"step:{num_match.group(1)}"
    return _re.sub(r"\s+", " ", text)


def _resolve_step_no(step_key: Any, step_lookup: dict[str, str]) -> str | None:
    """Resolve LLM step key into exact original step number used by payload."""
    key = str(step_key or "").strip()
    if not key:
        return None
    canonical = _canonical_step_key(key)
    return step_lookup.get(canonical) or step_lookup.get(key)


def _tokenize(text: str) -> set[str]:
    """Simple lexical tokenizer for fallback matching."""
    stop_words = {
        "the",
        "and",
        "for",
        "with",
        "from",
        "into",
        "that",
        "this",
        "step",
        "phase",
        "build",
        "create",
        "perform",
        "execute",
        "workflow",
        "journey",
    }
    tokens = set(_re.findall(r"[a-zA-Z][a-zA-Z0-9_-]{2,}", (text or "").lower()))
    return {t for t in tokens if t not in stop_words}


def _fallback_lexical_tool_match(
    steps: list[dict], tools: list[dict]
) -> dict[str, dict]:
    """
    Fallback matcher using token overlap between step text and tool name/description.

    This keeps mapping functional even when LLM returns malformed/unusable JSON.
    """
    tool_profiles: list[tuple[str, set[str]]] = []
    tool_names = {t["function"]["name"] for t in tools}
    for tool in tools:
        fn = tool.get("function", {})
        name = fn.get("name")
        if not name:
            continue
        desc = fn.get("description", "")
        profile_tokens = _tokenize(f"{name} {desc}")
        tool_profiles.append((name, profile_tokens))

    matches: dict[str, dict] = {}
    for idx, step in enumerate(steps, start=1):
        step_no = str(step.get("Step No.", f"Step: {idx}")).strip()
        step_text = f"{step.get('Step Name', '')} {step.get('Description', '')}"
        step_tokens = _tokenize(step_text)
        if not step_tokens:
            continue

        scored: list[tuple[int, str]] = []
        for tool_name, profile_tokens in tool_profiles:
            overlap = len(step_tokens & profile_tokens)
            if overlap > 0:
                scored.append((overlap, tool_name))

        if not scored:
            continue

        scored.sort(reverse=True)
        # Keep up to 2 tools when useful to support dependent execution.
        chain = [name for score, name in scored[:2] if score >= 2]
        if not chain:
            # Permit single weak match when nothing stronger is available.
            top_score, top_tool = scored[0]
            if top_score >= 1:
                chain = [top_tool]

        # Add explicit dependent partner tools for common flows when available.
        if (
            chain
            and chain[0] == "tavily_search"
            and "fetch" in tool_names
            and "fetch" not in chain
        ):
            chain.append("fetch")
        if (
            chain
            and chain[0] == "creative-brief"
            and "generateImageUrl" in tool_names
            and "generateImageUrl" not in chain
        ):
            chain.append("generateImageUrl")

        if chain:
            matches[step_no] = {
                "tool_name": chain[0],
                "tool_chain": chain,
                "source": "dynamic-fallback-lexical",
            }

    logger.info(
        f"[DynamicToolMatcher] Fallback lexical mapping matched {len(matches)}/{len(steps)} steps"
    )
    return matches
