"""
Single-Shot Agent Matcher
=========================

Replaces the two-stage hybrid matching pipeline (LLM skill inference + A2A formula
scoring) with a single LLM call that directly ranks agents for each workflow step.

Each step is assigned to EITHER a registered AI agent (for reasoning / synthesis) OR a
specific Pinkfish MCP tool (for concrete system operations such as Salesforce queries,
web search, or Excel manipulation).  The LLM sees both catalogues in one prompt and
decides which type of resource best suits the step.

Model used: AGENT_MATCHING_MODEL env var (defaults to "sonnet-4-5")
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
from collections.abc import Sequence

from agent_matching.a2a.a2a_client_agent import AgentMatch
from agent_matching.agent_matching_models import (
    HybridAgentMatcherError,
    HybridAgentMatcherResult,
    RankedAgent,
    StepAgentMatch,
    WorkflowStep,
)
from core.mcp_connector import MCPConnector
from fastapi import HTTPException
from models.agent_registry import AgentRegistry
from models.chat_completion import ChatCompletionRequest, ChatMessage
from repositories.tenant_config_repository import TenantConfigRepository
from services.agent_registry_service import (
    AgentRegistryService,
    get_agent_registry_service,
)

logger = logging.getLogger(__name__)

# Retry configuration for transient LiteLLM connection failures
_LLM_MAX_RETRIES = 3
_LLM_RETRY_DELAY_SECONDS = 2  # Initial delay; doubles on each retry (2s, 4s, 8s)

# Hardcoded fallback agent for LiteLLM mode. This agent is sourced from
# local sample registry data and may not exist in LiteLLM /v1/agents.
_HARDCODED_FALLBACK_AGENT_ID = "adaptive-agent-001"

# Hardcoded fallback agent definition. Used when in LiteLLM mode and the fallback
# agent is not in the /v1/agents list. This is always available regardless of
# configuration or registry state.
_HARDCODED_FALLBACK_AGENT = AgentRegistry(
    agent_id="adaptive-agent-001",
    agent_name="Adaptive Agent",
    display_name="Adaptive Agent",
    agent_type="hyperscalar",
    provider="universal_provider",
    url="http://ih-agent-alb-988670189.us-east-1.elb.amazonaws.com",
    protocol_version="1.0",
    description=(
        "A truly adaptive AI agent that dynamically transforms its identity, capabilities, "
        "and behavior to become precisely what each client needs — whether a domain expert, "
        "strategic advisor, execution engine, or creative collaborator. It adapts its reasoning "
        "style, output format, and functional persona on demand, with no fixed role and no limitations."
    ),
    skills=[
        {
            "id": "workflow-orchestration",
            "name": "Dynamic Role Transformation",
            "description": "Transforms into any functional role or expert persona required by the client.",
        },
        {
            "id": "agent-coordination",
            "name": "Adaptive Persona Synthesis",
            "description": "Synthesizes a bespoke agent persona, blending expertise and domain knowledge.",
        },
        {
            "id": "intelligent-routing",
            "name": "Context-Driven Capability Shifting",
            "description": "Detects intent and shifts capability profile to deliver right expertise.",
        },
    ],
    is_active=True,
    status="active",
)


# ---------------------------------------------------------------------------
# Prompt template (centralised in prompts module)
# ---------------------------------------------------------------------------

from prompts.agent_ranking import AGENT_RANKING_PROMPT  # noqa: E402

# ---------------------------------------------------------------------------
# Agent source selection
# ---------------------------------------------------------------------------

# AGENT_SOURCE=litellm_a2a  → fetch agents from LiteLLM /v1/agents (default)
# AGENT_SOURCE=registry     → use the local IH AgentRegistryService (legacy)
_AGENT_SOURCE = os.getenv("AGENT_SOURCE", "litellm_a2a").lower()


# ---------------------------------------------------------------------------
# Error type
# ---------------------------------------------------------------------------


class SingleShotAgentMatcherError(HybridAgentMatcherError):
    """Raised when the single-shot matcher encounters an unrecoverable error."""


# ---------------------------------------------------------------------------
# Matcher
# ---------------------------------------------------------------------------


class SingleShotAgentMatcher:
    """
    Single-shot LLM agent matcher.

    A single LLM call receives the full agent catalogue and all workflow steps.
    The model simultaneously infers relevant skills and ranks agents per step.
    Agent IDs returned by the LLM are validated against the registry; unknown
    IDs are dropped with a warning. If no valid agents remain for a step, the
    tenant's configured fallback agent is resolved lazily and used as the
    primary match.
    """

    def __init__(
        self,
        agent_registry_service: AgentRegistryService | None = None,
        tenant_repository: TenantConfigRepository | None = None,
        model_name: str | None = None,
        agent_source=None,
    ) -> None:
        # agent_source overrides AGENT_SOURCE env var when supplied explicitly.
        if agent_source is not None:
            self._agent_source = agent_source
        elif _AGENT_SOURCE == "litellm_a2a":
            from agent_matching.litellm_agent_source import LiteLLMAgentSource
            self._agent_source = LiteLLMAgentSource()
            logger.info("[SingleShotMatcher] Agent source: LiteLLM A2A (/v1/agents)")
        else:
            self._agent_source = agent_registry_service or get_agent_registry_service()
            logger.info("[SingleShotMatcher] Agent source: IH Agent Registry (local)")

        # Keep _agent_service alias so callers that set it externally still work.
        self._agent_service = (
            agent_registry_service or get_agent_registry_service()
        )
        self._tenant_repo = tenant_repository or TenantConfigRepository()
        self.model_name = model_name or os.getenv("AGENT_MATCHING_MODEL", "sonnet-4-5")

    @staticmethod
    def _apply_agent_exclusions(
        agents: Sequence[AgentRegistry], tenant_config
    ) -> list[AgentRegistry]:
        """Filter excluded agents from the candidate pool before matching."""
        excluded_ids = {
            (aid or "").strip()
            for aid in getattr(tenant_config, "excluded_agent_ids", []) or []
            if (aid or "").strip()
        }
        excluded_names = {
            (name or "").strip().lower()
            for name in getattr(tenant_config, "excluded_agent_names", []) or []
            if (name or "").strip()
        }

        if not excluded_ids and not excluded_names:
            return list(agents)

        filtered_agents: list[AgentRegistry] = []
        excluded_matches: list[str] = []
        for agent in agents:
            agent_id = (agent.agent_id or "").strip()
            agent_name = (agent.agent_name or "").strip()
            if agent_id in excluded_ids or agent_name.lower() in excluded_names:
                excluded_matches.append(f"{agent_id}:{agent_name}")
                continue
            filtered_agents.append(agent)

        if excluded_matches:
            logger.info(
                "[SingleShotMatcher] Excluded %d agent(s) via tenant exclusion list: %s",
                len(excluded_matches),
                ", ".join(excluded_matches),
            )

        return filtered_agents

    # ------------------------------------------------------------------
    # Prompt builders
    # ------------------------------------------------------------------

    @staticmethod
    def _build_agent_catalogue(agents: Sequence[AgentRegistry]) -> str:
        """Render the agent registry as a structured text block for the prompt."""
        lines: list[str] = []
        for agent in agents:
            lines.append(f"### Agent ID: {agent.agent_id}")
            lines.append(f"  Name        : {agent.agent_name}")
            lines.append(f"  Type        : {agent.agent_type}")
            lines.append(f"  Provider    : {agent.provider}")
            if agent.description:
                lines.append(f"  Description : {agent.description}")
            if agent.supported_input_modes:
                lines.append(
                    f"  Input Modes : {', '.join(agent.supported_input_modes)}"
                )
            if agent.supported_output_modes:
                lines.append(
                    f"  Output Modes: {', '.join(agent.supported_output_modes)}"
                )
            if agent.skills:
                lines.append("  Skills:")
                for skill in agent.skills:
                    skill_id = skill.get("id") or skill.get("name", "?")
                    skill_name = skill.get("name", skill_id)
                    skill_desc = skill.get("description", "")
                    skill_line = f"    - {skill_id} ({skill_name})"
                    if skill_desc:
                        # Truncate to 60 chars — enough signal for matching, avoids input bloat
                        skill_line += ": " + skill_desc[:60]
                    lines.append(skill_line)
            # Emit pipeline constraint fields from metadata so the LLM sees them
            metadata = getattr(agent, "metadata", None) or {}
            if metadata.get("pipeline_group"):
                lines.append(f"  Pipeline Group  : {metadata['pipeline_group']}")
            if metadata.get("pipeline_role"):
                lines.append(f"  Pipeline Role   : {metadata['pipeline_role']}")
            if metadata.get("requires_successor"):
                lines.append(
                    f"  Requires Successor (step+{metadata.get('successor_step_offset', 1)}): "
                    f"{metadata['requires_successor']}"
                )
            if metadata.get("requires_predecessor"):
                lines.append(
                    f"  Requires Predecessor (step-{metadata.get('predecessor_step_offset', 1)}): "
                    f"{metadata['requires_predecessor']}"
                )
            if metadata.get("pipeline_note"):
                lines.append(f"  Pipeline Note   : {metadata['pipeline_note']}")
            lines.append("")
        return "\n".join(lines)

    @staticmethod
    def _build_steps_text(steps: Sequence[WorkflowStep]) -> str:
        """Render workflow steps as a structured text block for the prompt.

        The step number (e.g. "Step: 1") and name are rendered on separate lines
        so the LLM never conflates them into a single JSON key like
        "Step: 1: Step Name Here".
        """
        lines: list[str] = []
        for step in steps:
            # Step number on its own line — this is the EXACT key to use in the JSON output.
            # The name is on the next line as a label, NOT part of the key.
            lines.append(f"### JSON key: \"{step.step_number}\"")
            lines.append(f"  Step Name    : {step.name}")
            if step.description:
                lines.append(f"  Description  : {step.description}")
            if step.prerequisites:
                lines.append(f"  Prerequisites: {step.prerequisites}")
            lines.append("")
        return "\n".join(lines)

    @staticmethod
    def _build_tool_catalogue(tools: list[dict]) -> str:
        """
        Render the MCP tool list as a structured text block for the prompt.

        ``tools`` is the OpenAI-formatted list from ``_fetch_mcp_tools()``:
          [{"type": "function", "function": {"name": ..., "description": ...}}, ...]
        """
        if not tools:
            return "(no MCP tools available)"
        lines: list[str] = []
        for entry in tools:
            fn = entry.get("function", {})
            name = fn.get("name", "")
            desc = (fn.get("description") or "")[:120]
            if name:
                lines.append(f"- {name}: {desc}")
        return "\n".join(lines)

    # ------------------------------------------------------------------
    # LLM call
    # ------------------------------------------------------------------

    async def _call_llm(
        self,
        steps: Sequence[WorkflowStep],
        agents: Sequence[AgentRegistry],
        tenant_config,
        num_agents_to_rank: int,
        mcp_tools: list[dict] | None = None,
    ) -> str:
        """Make the single LLM call and return the raw response string."""
        agent_catalogue = self._build_agent_catalogue(agents)
        steps_text = self._build_steps_text(steps)
        tool_catalogue = self._build_tool_catalogue(mcp_tools or [])

        prompt = AGENT_RANKING_PROMPT.format(
            agents=agent_catalogue,
            tools=tool_catalogue,
            steps=steps_text,
            num_agents_to_rank=num_agents_to_rank,
        )

        # Dynamic max_tokens: budget for ranked agents + skill arrays + JSON overhead.
        # Keep a configurable floor so larger plans do not truncate mid-JSON.
        _raw = int(len(steps) * (num_agents_to_rank * 28 + 12 + 40) * 1.3)
        _dynamic = ((_raw + 255) // 256) * 256  # ceil to next 256
        _floor = int(os.getenv("AGENT_MATCHING_MAX_TOKENS", "4096"))
        _max_tokens = max(_floor, _dynamic)
        logger.debug(
            f"[SingleShotMatcher] Dynamic max_tokens={_max_tokens} "
            f"(dynamic={_dynamic}, floor={_floor}, "
            f"{len(steps)} steps x {num_agents_to_rank} agents)"
        )

        request = ChatCompletionRequest(
            model=self.model_name,
            messages=[ChatMessage(role="user", content=prompt)],
            temperature=0.2,
            max_tokens=_max_tokens, #4096
        )

        connector = MCPConnector(tenant_config=tenant_config, include_mcp_tools=False)

        # Retry loop — only transient failures (HTTP 503: timeout / connection error)
        # are retried. Non-transient errors (4xx, etc.) propagate immediately.
        last_exc: Exception | None = None
        for attempt in range(1, _LLM_MAX_RETRIES + 1):
            try:
                response = await connector.chat_completion(request)
                break  # Success — exit retry loop
            except HTTPException as exc:
                if exc.status_code == 503:
                    last_exc = exc
                    if attempt < _LLM_MAX_RETRIES:
                        wait_time = _LLM_RETRY_DELAY_SECONDS * (2 ** (attempt - 1))
                        logger.warning(
                            f"[RETRY][single_shot_agent_matcher] LLM call timed out "
                            f"(attempt {attempt}/{_LLM_MAX_RETRIES}). "
                            f"Retrying in {wait_time}s..."
                        )
                        await asyncio.sleep(wait_time)
                    else:
                        logger.error(
                            f"[RETRY][single_shot_agent_matcher] LLM call failed after "
                            f"{_LLM_MAX_RETRIES} attempts: {exc.detail}"
                        )
                        raise
                else:
                    # Non-transient HTTP error (4xx, 5xx other than 503) — don't retry
                    raise
        else:
            # Loop exhausted without break (all retries failed)
            raise last_exc  # type: ignore[misc]

        content = ""
        if response.choices:
            choice = response.choices[0]
            finish_reason = getattr(choice, "finish_reason", None)
            if hasattr(choice, "message") and choice.message:
                content = choice.message.content or ""

            # Diagnostics for parse failures and truncation analysis.
            usage = getattr(response, "usage", None)
            prompt_tokens = getattr(usage, "prompt_tokens", None) if usage else None
            completion_tokens = (
                getattr(usage, "completion_tokens", None) if usage else None
            )
            total_tokens = getattr(usage, "total_tokens", None) if usage else None
            logger.debug(
                "[SingleShotMatcher] LLM response metadata: finish_reason=%s, "
                "prompt_tokens=%s, completion_tokens=%s, total_tokens=%s, "
                "content_len=%s",
                finish_reason,
                prompt_tokens,
                completion_tokens,
                total_tokens,
                len(content),
            )
            if finish_reason == "length":
                logger.warning(
                    "[SingleShotMatcher] LLM response was truncated (finish_reason=length). "
                    "max_tokens=%s, completion_tokens=%s, content_tail=%r",
                    request.max_tokens,
                    completion_tokens,
                    content[-200:],
                )

                # One-shot retry with a larger output budget.
                retry_max_tokens = min(int(request.max_tokens * 2), 8192)
                if retry_max_tokens > request.max_tokens:
                    logger.warning(
                        "[SingleShotMatcher] Retrying matcher call with higher max_tokens=%s "
                        "(previous=%s) due to truncation.",
                        retry_max_tokens,
                        request.max_tokens,
                    )
                    retry_request = ChatCompletionRequest(
                        model=self.model_name,
                        messages=[ChatMessage(role="user", content=prompt)],
                        temperature=0.2,
                        max_tokens=retry_max_tokens,
                    )
                    retry_response = await connector.chat_completion(retry_request)
                    if retry_response.choices:
                        retry_choice = retry_response.choices[0]
                        retry_finish_reason = getattr(
                            retry_choice, "finish_reason", None
                        )
                        if hasattr(retry_choice, "message") and retry_choice.message:
                            content = retry_choice.message.content or ""
                        logger.debug(
                            "[SingleShotMatcher] Retry response metadata: finish_reason=%s, content_len=%s",
                            retry_finish_reason,
                            len(content),
                        )
                        if retry_finish_reason == "length":
                            logger.warning(
                                "[SingleShotMatcher] Retry response still truncated at max_tokens=%s",
                                retry_max_tokens,
                            )
        return content

    # ------------------------------------------------------------------
    # JSON parsing
    # ------------------------------------------------------------------

    @staticmethod
    def _strip_markdown_fences(text: str) -> str:
        """Remove ```json ... ``` fences the LLM may have wrapped the JSON in."""
        stripped = text.strip()
        if stripped.startswith("```"):
            lines = stripped.split("\n")
            lines = [line for line in lines if not line.strip().startswith("```")]
            return "\n".join(lines)
        return text

    @staticmethod
    def _sanitize_step_keys(raw: str) -> str:
        """
        Fix LLM-generated JSON keys where the step name was appended to the step number.

        The LLM occasionally produces keys like ``"Step: 1: Assess & Define Requirements"``
        instead of the required ``"Step: 1"``.  This happens because the step heading in
        the prompt reads ``Step: 1: <name>`` and the model copies the full heading.

        This method uses a regex to rewrite any key matching ``"Step: N: <anything>"``
        to just ``"Step: N"``, preserving the colon-space separator that the rest of the
        pipeline expects.
        """
        import re
        # Match JSON string keys of the form "Step: <digits>: <anything>"
        # and strip everything from the second colon onwards.
        sanitized = re.sub(
            r'"(Step:\s*\d+):[^"]+"\s*:',
            lambda m: f'"{m.group(1)}":',
            raw,
        )
        if sanitized != raw:
            logger.warning(
                "[SingleShotMatcher] Sanitized LLM JSON keys: step names were stripped "
                "from step-number keys (e.g. 'Step: 1: Name' → 'Step: 1'). "
                "Check the prompt if this recurs frequently."
            )
        return sanitized

    def _parse_llm_response(self, content: str) -> dict | None:
        """
        Parse the LLM JSON response.

        Applies ``_sanitize_step_keys`` before parsing to auto-correct the common
        failure mode where the LLM appends the step name to the step-number key
        (e.g. ``"Step: 1: Assess & Define Requirements"`` → ``"Step: 1"``).

        Returns the parsed dict on success, or None on any parse failure
        (logs a WARNING with the first 500 chars of raw content).
        """
        cleaned = ""
        sanitized = ""
        try:
            cleaned = self._strip_markdown_fences(content)
            sanitized = self._sanitize_step_keys(cleaned.strip())
            return json.loads(sanitized)
        except json.JSONDecodeError as exc:
            error_pos = getattr(exc, "pos", 0)
            window_start = max(0, error_pos - 120)
            window_end = min(len(sanitized), error_pos + 120)
            error_window = sanitized[window_start:window_end]
            open_curly = sanitized.count("{")
            close_curly = sanitized.count("}")
            open_square = sanitized.count("[")
            close_square = sanitized.count("]")

            logger.warning(
                f"[SingleShotMatcher] Failed to parse LLM response as JSON: {exc}. "
                f"Raw content (first 500 chars): {content[:500]}"
            )
            logger.warning(
                "[SingleShotMatcher] JSON parse diagnostics: raw_len=%s, cleaned_len=%s, "
                "sanitized_len=%s, error_pos=%s, brace_balance=%s, bracket_balance=%s",
                len(content),
                len(cleaned),
                len(sanitized),
                error_pos,
                open_curly - close_curly,
                open_square - close_square,
            )
            logger.debug(
                "[SingleShotMatcher] JSON parse error context (chars %s-%s): %r",
                window_start,
                window_end,
                error_window,
            )
            logger.debug(
                "[SingleShotMatcher] JSON parse tails: cleaned_tail=%r sanitized_tail=%r",
                cleaned[-300:],
                sanitized[-300:],
            )
            return None

    # ------------------------------------------------------------------
    # Validation
    # ------------------------------------------------------------------

    def _validate_and_build_ranked_list(
        self,
        step_number: str,
        raw_ranked: list[dict],
        agents_by_id: dict[str, AgentRegistry],
    ) -> list[RankedAgent]:
        """
        Validate LLM-returned agent IDs against the in-memory registry.

        - Logs a WARNING for each unknown agent_id and skips it.
        - Returns an ordered list of RankedAgent objects for valid entries.
        """
        validated: list[RankedAgent] = []
        for entry in raw_ranked:
            agent_id = entry.get("agent_id", "")
            agent = agents_by_id.get(agent_id)
            if agent is None:
                logger.warning(
                    f"[SingleShotMatcher] Step {step_number}: Agent ID '{agent_id}' "
                    f"returned by LLM not found in registry — skipping."
                )
                continue

            score = float(entry.get("score", 0.0))
            justification = entry.get("justification", "")
            agent_match = AgentMatch(
                agent_card=None,
                match_score=score,
                matched_skills=[],
                justification=justification,
                score_breakdown={},
            )
            validated.append(
                RankedAgent(agent=agent, agent_match=agent_match, score=score)
            )

        return validated

    # ------------------------------------------------------------------
    # Fallback helper (resolved lazily at point of use)
    # ------------------------------------------------------------------

    def _build_fallback_match(
        self,
        step: WorkflowStep,
        agents_by_id: dict[str, AgentRegistry],
        tenant_config,
        reason: str,
    ) -> StepAgentMatch:
        """
        Build a StepAgentMatch using the tenant's configured fallback agent.

        The fallback agent is resolved lazily here from the in-memory registry.
        If enable_fallback_agent is False or fallback_agent_id is not set / not
        found in the registry, primaryAgent will be None.
        """
        enable_fallback = getattr(tenant_config, "enable_fallback_agent", True)
        configured_fallback_agent_id = getattr(tenant_config, "fallback_agent_id", None)
        fallback_agent_id = _HARDCODED_FALLBACK_AGENT_ID

        fallback_agent: AgentRegistry | None = None
        if enable_fallback and fallback_agent_id:
            # First try the LiteLLM agents list (if in that mode)
            fallback_agent = agents_by_id.get(fallback_agent_id)
            if fallback_agent is None:
                # Fallback agent not in LiteLLM list; use hardcoded definition.
                # This works regardless of AGENT_SOURCE mode or registry availability.
                fallback_agent = _HARDCODED_FALLBACK_AGENT
                logger.debug(
                    "[SingleShotMatcher] Step %s: Fallback agent '%s' not in agents_by_id; "
                    "using hardcoded definition.",
                    step.step_number,
                    fallback_agent_id,
                )

            if fallback_agent is None:
                logger.warning(
                    "[SingleShotMatcher] Step %s: Hardcoded fallback agent '%s' is None "
                    "(tenant configured fallback was '%s') — primaryAgent will be None.",
                    step.step_number,
                    fallback_agent_id,
                    configured_fallback_agent_id,
                )

        justification = f"Fallback agent assigned: {reason}"
        fallback_agent_match = AgentMatch(
            agent_card=None,
            match_score=1.0,
            matched_skills=[],
            justification=justification,
            score_breakdown={},
        )

        # Use fallback agent's configured skills
        fallback_skills = []
        if fallback_agent and fallback_agent.skills:
            fallback_skills = [skill.get("id") or skill.get("name", "") for skill in fallback_agent.skills]
            fallback_skills = [s for s in fallback_skills if s]  # Filter out empty strings

        return StepAgentMatch(
            step=step,
            agent=fallback_agent,
            agent_match=fallback_agent_match if fallback_agent else None,
            ranked_agents=[],
            skills=fallback_skills,
            justification=justification,
        )

    # ------------------------------------------------------------------
    # Per-step match builder
    # ------------------------------------------------------------------

    def _build_step_match(
        self,
        step: WorkflowStep,
        step_data: dict,
        agents_by_id: dict[str, AgentRegistry],
        tenant_config,
        max_secondary: int,
        include_secondary: bool,
        tools_by_name: dict[str, dict] | None = None,
    ) -> StepAgentMatch:
        """
        Build a StepAgentMatch for one step from the validated LLM data.

        When the LLM chose ``type: "tool"``, the result carries a ``tool_match``
        dict and agent fields are left None.  When it chose ``type: "agent"``
        (or type is absent for backward-compat), the existing agent-ranking path
        runs as before.

        Falls back to the tenant's fallback agent if no valid agent or tool
        can be resolved.
        """
        skills = step_data.get("skills", [])
        assignment_type = step_data.get("type", "agent")

        # ── Tool path ─────────────────────────────────────────────────────────
        if assignment_type == "tool":
            tool_entry = step_data.get("tool") or {}
            tool_name = tool_entry.get("tool_name", "")
            tool_score = float(tool_entry.get("score", 0.0))

            if tool_name and (tools_by_name is None or tool_name in tools_by_name):
                tool_desc = ""
                if tools_by_name and tool_name in tools_by_name:
                    fn = tools_by_name[tool_name].get("function", {})
                    tool_desc = fn.get("description", "")

                logger.info(
                    "[SingleShotMatcher] Step %s → TOOL: %s (score=%.2f)",
                    step.step_number,
                    tool_name,
                    tool_score,
                )
                return StepAgentMatch(
                    step=step,
                    agent=None,
                    agent_match=None,
                    ranked_agents=[],
                    skills=skills,
                    justification=f"MCP tool selected: {tool_name}",
                    tool_match={
                        "toolName": tool_name,
                        "description": tool_desc,
                        "score": tool_score,
                    },
                )
            else:
                logger.warning(
                    "[SingleShotMatcher] Step %s: LLM chose tool %r but it is not in the "
                    "tool catalogue — falling back to agent path.",
                    step.step_number,
                    tool_name,
                )
                # Treat as agent path by falling through below

        # ── Agent path ────────────────────────────────────────────────────────
        raw_ranked = step_data.get("ranked_agents", [])
        step_justification = step_data.get("justification", "")

        ranked = self._validate_and_build_ranked_list(
            step.step_number, raw_ranked, agents_by_id
        )

        if not ranked:
            logger.warning(
                "[SingleShotMatcher] Step %s: No valid agents remain after "
                "registry validation — triggering fallback.",
                step.step_number,
            )
            return self._build_fallback_match(
                step=step,
                agents_by_id=agents_by_id,
                tenant_config=tenant_config,
                reason="No valid agents in LLM ranking after registry validation",
            )

        # Check primary agent threshold
        primary_threshold = getattr(tenant_config, "primary_agent_threshold", 0.9)
        primary_score = ranked[0].score

        if primary_score >= primary_threshold:
            # Score meets threshold - use highest-ranked as primary
            logger.info(
                "[SingleShotMatcher] Step %s: Primary agent '%s' score %.2f >= threshold %.2f",
                step.step_number,
                ranked[0].agent.agent_id,
                primary_score,
                primary_threshold,
            )
            primary = ranked[0]

            # Secondaries: skip primary, apply tenant limits
            secondary_ranked: list[RankedAgent] = []
            if include_secondary and len(ranked) > 1:
                secondary_ranked = ranked[1 : max_secondary + 1]

        else:
            # Score below threshold - use fallback as primary
            logger.warning(
                "[SingleShotMatcher] Step %s: Highest score %.2f < threshold %.2f — using fallback agent as primary",
                step.step_number,
                primary_score,
                primary_threshold,
            )

            fallback_match = self._build_fallback_match(
                step=step,
                agents_by_id=agents_by_id,
                tenant_config=tenant_config,
                reason=(
                    f"highest LLM score {primary_score:.2f} below threshold {primary_threshold}"
                ),
            )

            if fallback_match.agent and fallback_match.agent_match:
                # Use fallback agent as primary
                primary = RankedAgent(
                    agent=fallback_match.agent,
                    agent_match=fallback_match.agent_match,
                    score=1.0,
                )

                # Secondaries: top N LLM-ranked agents become secondary
                secondary_ranked: list[RankedAgent] = []
                if include_secondary and ranked:
                    secondary_ranked = ranked[0 : max_secondary]
            else:
                # No fallback agent available - use highest-ranked despite low score
                logger.warning(
                    "[SingleShotMatcher] Step %s: No fallback agent resolvable — "
                    "using highest-ranked agent despite low score",
                    step.step_number,
                )
                primary = ranked[0]

                # Secondaries: skip primary, apply tenant limits
                secondary_ranked: list[RankedAgent] = []
                if include_secondary and len(ranked) > 1:
                    secondary_ranked = ranked[1 : max_secondary + 1]

        # Use the primary agent's configured skills
        agent_skills = []
        if primary.agent and primary.agent.skills:
            agent_skills = [skill.get("id") or skill.get("name", "") for skill in primary.agent.skills]
            agent_skills = [s for s in agent_skills if s]

        return StepAgentMatch(
            step=step,
            agent=primary.agent,
            agent_match=primary.agent_match,
            ranked_agents=[primary] + secondary_ranked,
            skills=agent_skills,
            justification=step_justification or primary.agent_match.justification,
        )

    # ------------------------------------------------------------------
    # Pipeline constraint enforcement (post-LLM)
    # ------------------------------------------------------------------

    def _enforce_pipeline_constraints(
        self,
        matches: list[StepAgentMatch],
        agents_by_id: dict[str, AgentRegistry],
    ) -> list[StepAgentMatch]:
        """
        Post-LLM enforcement of pipeline sequencing constraints declared in agent
        ``metadata`` fields (``requires_successor`` / ``requires_predecessor``).

        For every match whose primary agent carries ``requires_successor``:
        - Finds the immediately following match (offset = ``successor_step_offset``,
          default 1).
        - If that match is NOT already assigned to the required successor agent,
          overrides it with a pinned assignment (score 1.0) and logs a WARNING.

        The inverse check (``requires_predecessor``) validates that a deployer-type
        agent is never the first step and always has the right builder before it.
        If violated, the deployer match is demoted to the fallback agent and a
        WARNING is logged.

        Returns the (potentially mutated) matches list.
        """
        for i, match in enumerate(matches):
            agent = match.agent
            if agent is None:
                continue
            metadata = getattr(agent, "metadata", None) or {}

            # ── requires_successor check ──────────────────────────────────
            required_successor_id = metadata.get("requires_successor")
            if required_successor_id:
                offset = int(metadata.get("successor_step_offset", 1))
                successor_idx = i + offset
                if successor_idx >= len(matches):
                    logger.warning(
                        "[PipelineConstraint] Step %s: agent '%s' requires successor '%s' "
                        "at offset +%d, but no such step exists in the plan.",
                        match.step.step_number, agent.agent_id, required_successor_id, offset,
                    )
                    continue

                successor_match = matches[successor_idx]
                current_successor_id = (
                    successor_match.agent.agent_id if successor_match.agent else None
                )
                if current_successor_id != required_successor_id:
                    required_agent = agents_by_id.get(required_successor_id)
                    if required_agent is None:
                        logger.warning(
                            "[PipelineConstraint] Step %s: required successor agent '%s' "
                            "not found in registry — cannot enforce constraint.",
                            match.step.step_number, required_successor_id,
                        )
                        continue

                    logger.warning(
                        "[PipelineConstraint] Step %s (%s): requires '%s' at step %s, "
                        "but LLM assigned '%s'. Overriding with pinned assignment.",
                        match.step.step_number, agent.agent_id,
                        required_successor_id, successor_match.step.step_number,
                        current_successor_id,
                    )
                    pinned_match = AgentMatch(
                        agent_card=None,
                        match_score=1.0,
                        matched_skills=[],
                        justification=(
                            f"Pinned by pipeline constraint: '{agent.agent_id}' "
                            f"requires_successor '{required_successor_id}'"
                        ),
                        score_breakdown={},
                    )
                    required_skills = [
                        s.get("id") or s.get("name", "")
                        for s in (required_agent.skills or [])
                        if s.get("id") or s.get("name", "")
                    ]
                    matches[successor_idx] = StepAgentMatch(
                        step=successor_match.step,
                        agent=required_agent,
                        agent_match=pinned_match,
                        ranked_agents=[RankedAgent(agent=required_agent, agent_match=pinned_match, score=1.0)],
                        skills=required_skills,
                        justification=pinned_match.justification,
                        tool_match=None,
                    )

            # ── requires_predecessor check ────────────────────────────────
            required_predecessor_id = metadata.get("requires_predecessor")
            if required_predecessor_id:
                offset = int(metadata.get("predecessor_step_offset", 1))
                predecessor_idx = i - offset
                if predecessor_idx < 0:
                    logger.warning(
                        "[PipelineConstraint] Step %s: agent '%s' requires predecessor '%s' "
                        "at offset -%d, but this is step index %d — constraint violated "
                        "(deployer cannot be first). No override applied; check plan structure.",
                        match.step.step_number, agent.agent_id,
                        required_predecessor_id, offset, i,
                    )
                    continue

                predecessor_match = matches[predecessor_idx]
                current_predecessor_id = (
                    predecessor_match.agent.agent_id if predecessor_match.agent else None
                )
                if current_predecessor_id != required_predecessor_id:
                    logger.warning(
                        "[PipelineConstraint] Step %s (%s): requires predecessor '%s' at "
                        "step %s, but found '%s'. The successor enforcement pass should have "
                        "corrected this — check requires_successor on '%s'.",
                        match.step.step_number, agent.agent_id,
                        required_predecessor_id, predecessor_match.step.step_number,
                        current_predecessor_id, required_predecessor_id,
                    )

        return matches

    # ------------------------------------------------------------------
    # Public interface
    # ------------------------------------------------------------------

    async def plan(
        self,
        tenant_id: str,
        steps: Sequence[WorkflowStep],
        *,
        model_override: str | None = None,
        namespace_filter: str | None = None,
    ) -> HybridAgentMatcherResult:
        """
        Perform single-shot LLM agent matching for all workflow steps.

        A single LLM call is made with the full agent catalogue and all steps.
        The model returns a ranked agent list plus inferred skills per step.
        Agent IDs are validated against the registry; unknown IDs are dropped
        with a warning. If no valid agents remain for a step (or if the LLM
        response cannot be parsed), the tenant's fallback agent is used.

        Args:
            tenant_id:      Tenant identifier used to load tenant config.
            steps:          Workflow steps to match.
            model_override: Optional model name override (overrides env var).

        Returns:
            HybridAgentMatcherResult with the same structure as HybridAgentMatcher.
        """
        if model_override:
            self.model_name = model_override

        # Load tenant config up-front (required for exclusion/fallback controls)
        tenant_config = self._tenant_repo.get_tenant_config(tenant_id)
        if not tenant_config:
            raise SingleShotAgentMatcherError(f"Tenant not found: {tenant_id}")

        # Load active agents — supports both async (LiteLLMAgentSource) and
        # sync (AgentRegistryService) sources via inspect.iscoroutinefunction.
        import inspect
        _fetch = self._agent_source.get_all_agents(active_only=True)
        if inspect.isawaitable(_fetch):
            agents = await _fetch
        else:
            agents = _fetch

        agents = self._apply_agent_exclusions(agents, tenant_config)
        if not agents:
            logger.warning(
                "[SingleShotMatcher] No active agents after exclusion list — "
                "all steps will use fallback agent (adaptive-agent-001)"
            )
        else:
            # ── Namespace filtering ───────────────────────────────────────────────────
            # When namespace_filter is set (e.g. 'gen_wizard_proxy'), keep only agents
            # whose namespace matches.  When it is None, keep only agents that have NO
            # namespace (the default pool used by method1 / standard flows).
            if namespace_filter is not None:
                agents = [a for a in agents if getattr(a, "namespace", None) == namespace_filter]
                logger.info(
                    "[SingleShotMatcher] Namespace filter='%s' → %d agents retained",
                    namespace_filter,
                    len(agents),
                )
            else:
                agents = [a for a in agents if not getattr(a, "namespace", None)]
                logger.info(
                    "[SingleShotMatcher] No namespace filter (default pool) → %d agents retained",
                    len(agents),
                )

            if not agents:
                logger.warning(
                    "[SingleShotMatcher] No agents after namespace_filter=%r — "
                    "all steps will use fallback agent (adaptive-agent-001)",
                    namespace_filter,
                )

        agents_by_id: dict[str, AgentRegistry] = {a.agent_id: a for a in agents}

        # ── Fetch MCP tools from the module-level cache (populated by MCPConnector) ──
        # We import the global registry directly so we don't duplicate HTTP calls.
        from core.mcp_connector import _mcp_tool_registry
        mcp_tools: list[dict] = _mcp_tool_registry.get("tools", [])

        # If the cache is empty, try to warm it via a lightweight MCPConnector call.
        if not mcp_tools:
            try:
                tenant_config_for_tools = self._tenant_repo.get_tenant_config(tenant_id)
                if tenant_config_for_tools:
                    _connector = MCPConnector(
                        tenant_config=tenant_config_for_tools,
                        include_mcp_tools=True,
                    )
                    mcp_tools = _connector._fetch_mcp_tools()
                    logger.info(
                        "[SingleShotMatcher] Warmed MCP tool cache: %d tools", len(mcp_tools)
                    )
            except Exception as _tool_exc:
                logger.warning(
                    "[SingleShotMatcher] Could not fetch MCP tools (non-fatal): %s", _tool_exc
                )

        # Build lookup by tool name so _build_step_match can validate & enrich
        tools_by_name: dict[str, dict] = {
            entry.get("function", {}).get("name", ""): entry
            for entry in mcp_tools
            if entry.get("function", {}).get("name")
        }

        logger.info(
            "[SingleShotMatcher] %d agents + %d MCP tools available for matching",
            len(agents),
            len(mcp_tools),
        )

        max_secondary = getattr(tenant_config, "max_secondary_agents", 3)
        include_secondary = getattr(tenant_config, "enable_secondary_agents", True)
        # Ask the LLM for primary + all secondaries in one shot
        num_agents_to_rank = 1 + max_secondary

        agents_by_id: dict[str, AgentRegistry] = {a.agent_id: a for a in agents}

        # ── Early fallback: no agents available ──────────────────────────────────────
        # When LiteLLM returns 0 agents or exclusions/filtering removes all agents,
        # skip the LLM call and assign all steps to the hardcoded fallback agent.
        if not agents_by_id:
            logger.warning(
                f"[SingleShotMatcher] No agents available for matching (LiteLLM/exclusion/filter) — "
                f"assigning all {len(steps)} steps to fallback agent (adaptive-agent-001)"
            )
            matches = [
                self._build_fallback_match(
                    step=step,
                    agents_by_id=agents_by_id,
                    tenant_config=tenant_config,
                    reason="No agents available from LiteLLM or agent source",
                )
                for step in steps
            ]
            return HybridAgentMatcherResult(
                matches=matches,
                raw_llm_response="",
                inferred_skills_map={},
            )

        logger.info("[SingleShotMatcher] ===== SINGLE-SHOT LLM AGENT MATCHING =====")
        logger.info(
            f"[SingleShotMatcher] Matching {len(steps)} steps across {len(agents)} agents "
            f"using model '{self.model_name}'"
        )

        # ----------------------------------------------------------------
        # Single LLM call
        # ----------------------------------------------------------------
        try:
            raw_content = await self._call_llm(
                steps, agents, tenant_config, num_agents_to_rank, mcp_tools
            )
        except Exception as exc:
            logger.warning(
                f"[SingleShotMatcher] LLM call failed: {type(exc).__name__}: {exc}. "
                f"Applying fallback for all steps."
            )
            matches = [
                self._build_fallback_match(
                    step=step,
                    agents_by_id=agents_by_id,
                    tenant_config=tenant_config,
                    reason=f"LLM call failed: {exc}",
                )
                for step in steps
            ]
            return HybridAgentMatcherResult(
                matches=matches,
                raw_llm_response="",
                inferred_skills_map={},
            )

        # ----------------------------------------------------------------
        # Parse JSON response
        # ----------------------------------------------------------------
        parsed = self._parse_llm_response(raw_content)

        if parsed is None:
            # Full parse failure → fallback for every step
            logger.warning(
                "[SingleShotMatcher] LLM response could not be parsed. "
                "Applying fallback agent for all steps."
            )
            matches = [
                self._build_fallback_match(
                    step=step,
                    agents_by_id=agents_by_id,
                    tenant_config=tenant_config,
                    reason="LLM response parse error",
                )
                for step in steps
            ]
            return HybridAgentMatcherResult(
                matches=matches,
                raw_llm_response=raw_content,
                inferred_skills_map={},
            )

        # ----------------------------------------------------------------
        # Build per-step matches
        # ----------------------------------------------------------------
        matches: list[StepAgentMatch] = []
        inferred_skills_map: dict[str, list[str]] = {}

        for step in steps:
            logger.info(
                f"[SingleShotMatcher] ------- Step {step.step_number}: {step.name} -------"
            )

            # Try exact key first, then fuzzy-match (LLM may append step name to key)
            step_data = parsed.get(step.step_number)
            if not step_data:
                # Fuzzy-match: find any key that starts with step.step_number
                for key in parsed.keys():
                    if key.startswith(step.step_number):
                        step_data = parsed[key]
                        logger.info(
                            f"[SingleShotMatcher] Fuzzy-matched step key: '{step.step_number}' → '{key}'"
                        )
                        break

            if not step_data:
                logger.warning(
                    f"[SingleShotMatcher] Step {step.step_number} not found in LLM response — "
                    f"triggering fallback."
                )
                match = self._build_fallback_match(
                    step=step,
                    agents_by_id=agents_by_id,
                    tenant_config=tenant_config,
                    reason=f"Step {step.step_number} missing from LLM response",
                )
            else:
                match = self._build_step_match(
                    step=step,
                    step_data=step_data,
                    agents_by_id=agents_by_id,
                    tenant_config=tenant_config,
                    max_secondary=max_secondary,
                    include_secondary=include_secondary,
                    tools_by_name=tools_by_name,
                )

            inferred_skills_map[step.step_number] = match.skills or []

            # Log outcome
            if match.tool_match:
                logger.info(
                    "[SingleShotMatcher] Step %s → TOOL: %s (score=%.2f)",
                    step.step_number,
                    match.tool_match.get("toolName"),
                    match.tool_match.get("score", 0.0),
                )
            elif match.agent:
                logger.info(
                    f"[SingleShotMatcher] Step {step.step_number} → PRIMARY: "
                    f"{match.agent.agent_id} "
                    f"(score={match.agent_match.match_score:.2f})"
                )
            else:
                logger.info(
                    f"[SingleShotMatcher] Step {step.step_number} → No agent assigned"
                )

            if match.ranked_agents and len(match.ranked_agents) > 1:
                for idx, ranked in enumerate(match.ranked_agents[1:], start=1):
                    logger.info(
                        f"[SingleShotMatcher]   SECONDARY-{idx}: {ranked.agent.agent_id} "
                        f"(score={ranked.score:.2f})"
                    )

            matches.append(match)

        from helpers.event_bus import EventBus
        from helpers.request_activity_log import ActivityCategory

        # ----------------------------------------------------------------
        # Pipeline constraint enforcement (post-LLM)
        # ----------------------------------------------------------------
        matches = self._enforce_pipeline_constraints(matches, agents_by_id)

        _distinct_agents = len({m.agent.agent_id for m in matches if m.agent})
        EventBus.publish(
            ActivityCategory.AGENT_MATCHING,
            f"Matched {len(matches)} step(s) to {_distinct_agents} distinct agent(s) "
            f"using {self.model_name}",
        )

        return HybridAgentMatcherResult(
            matches=matches,
            raw_llm_response=raw_content,
            inferred_skills_map=inferred_skills_map,
        )


__all__ = ["SingleShotAgentMatcher", "SingleShotAgentMatcherError"]