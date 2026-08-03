"""
Single-Shot Agent Matcher
=========================

Replaces the two-stage hybrid matching pipeline (LLM skill inference + A2A formula
scoring) with a single LLM call that directly ranks agents for each workflow step.

The scoring criteria previously computed by formula are embedded as explicit priority
weighting instructions in the prompt, so the LLM reasons about them holistically:

  - Skill relevance          (40%)
  - Input mode compatibility  (15%)
  - Output mode compatibility (15%)
  - Capability requirements   (10%)
  - Provider / platform fit    (5%)
  - Overall step-agent alignment (15%)

Model used: AGENT_MATCHING_MODEL env var (defaults to "bedrock-claude-sonnet-4-5")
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


# ---------------------------------------------------------------------------
# Prompt template (centralised in prompts module)
# ---------------------------------------------------------------------------

from prompts.agent_ranking import AGENT_RANKING_PROMPT  # noqa: E402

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

    For forward-engineering journeys (``is_forward_eng=True`` in matching_flags)
    the catalogue is restricted to only the relevant agents before the LLM call,
    so the LLM can only assign from the correct set:

    With Figma URL (6 agents):
      figma-processor-018, specwriter-015, contract-architect-017,
      codebuilder-009, engineer-006, deployer-010

    Without Figma URL (5 agents):
      specwriter-015, contract-architect-017, codebuilder-009,
      engineer-006, deployer-010
    """

    # Allowed agent sets for forward-engineering flows.
    # Used to restrict the catalogue passed to the LLM.
    _FWD_ENG_AGENTS_WITH_FIGMA: list[str] = [
        "figma-processor-018",
        "specwriter-015",
        "contract-architect-017",
        "codebuilder-009",
        "engineer-006",
        "deployer-010",
    ]
    _FWD_ENG_AGENTS_WITHOUT_FIGMA: list[str] = [
        "specwriter-015",
        "contract-architect-017",
        "codebuilder-009",
        "engineer-006",
        "deployer-010",
    ]

    def __init__(
        self,
        agent_registry_service: AgentRegistryService | None = None,
        tenant_repository: TenantConfigRepository | None = None,
        model_name: str | None = None,
    ) -> None:
        self._agent_service = agent_registry_service or get_agent_registry_service()
        self._tenant_repo = tenant_repository or TenantConfigRepository()
        self.model_name = model_name or os.getenv(
            "AGENT_MATCHING_MODEL", "bedrock-claude-sonnet-4-5"
        )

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
                        skill_line += ": " + skill_desc[:100]
                    lines.append(skill_line)
            # Include input_schema so the LLM can reason about data dependencies
            input_schema = agent.runtime.get("input_schema") if agent.runtime else None
            if input_schema:
                schema_fields = []
                for field_name, field_def in input_schema.items():
                    req = "required" if field_def.get("required") else "optional"
                    schema_fields.append(f"{field_name} ({req})")
                if schema_fields:
                    lines.append(f"  Input Schema: {', '.join(schema_fields)}")
            # Include dependencies so the LLM knows which agent must be assigned
            # to a preceding step before this agent can be selected.
            if agent.dependencies:
                lines.append(
                    f"  Requires    : {', '.join(agent.dependencies)} "
                    f"(these agent IDs MUST be assigned to a preceding step before this agent can be used)"
                )
            lines.append("")
        return "\n".join(lines)

    @staticmethod
    def _build_steps_text(steps: Sequence[WorkflowStep]) -> str:
        """Render workflow steps as a structured text block for the prompt."""
        lines: list[str] = []
        for step in steps:
            lines.append(f"### {step.step_number}: {step.name}")
            if step.description:
                lines.append(f"  Description  : {step.description}")
            if step.prerequisites:
                lines.append(f"  Prerequisites: {step.prerequisites}")
            lines.append("")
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
    ) -> str:
        """Make the single LLM call and return the raw response string."""
        agent_catalogue = self._build_agent_catalogue(agents)
        steps_text = self._build_steps_text(steps)

        prompt = AGENT_RANKING_PROMPT.format(
            agents=agent_catalogue,
            steps=steps_text,
            num_agents_to_rank=num_agents_to_rank,
        )

        # max_tokens: dynamic estimate scaled to plan size, floored by AGENT_MATCHING_MAX_TOKENS (default 4096).
        # Formula: num_steps * (num_agents_to_rank * ~28 tokens per agent entry + ~12 tokens for depends_on + ~40 tokens for skills/structure) * 1.3 buffer
        _min_tokens = int(os.getenv("AGENT_MATCHING_MAX_TOKENS", "4096"))
        _raw = int(len(steps) * (num_agents_to_rank * 28 + 12 + 40) * 1.3)
        _dynamic = ((_raw + 255) // 256) * 256  # ceil to next 256
        _max_tokens = max(_min_tokens, _dynamic)
        logger.debug(
            f"[SingleShotMatcher] max_tokens={_max_tokens} "
            f"(dynamic={_dynamic}, floor={_min_tokens}, "
            f"{len(steps)} steps x {num_agents_to_rank} agents)"
        )

        request = ChatCompletionRequest(
            model=self.model_name,
            messages=[ChatMessage(role="user", content=prompt)],
            temperature=0.2,
            max_tokens=_max_tokens,  # 4096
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
            if hasattr(choice, "message") and choice.message:
                content = choice.message.content or ""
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

    def _parse_llm_response(self, content: str) -> dict | None:
        """
        Parse the LLM JSON response.

        Returns the parsed dict on success, or None on any parse failure
        (logs a WARNING with the first 500 chars of raw content).
        """
        try:
            cleaned = self._strip_markdown_fences(content)
            return json.loads(cleaned.strip())
        except json.JSONDecodeError as exc:
            logger.warning(
                f"[SingleShotMatcher] Failed to parse LLM response as JSON: {exc}. "
                f"Raw content (first 500 chars): {content[:500]}"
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
        fallback_agent_id = getattr(tenant_config, "fallback_agent_id", None)

        fallback_agent: AgentRegistry | None = None
        if enable_fallback and fallback_agent_id:
            fallback_agent = agents_by_id.get(fallback_agent_id)
            if fallback_agent is None:
                logger.warning(
                    f"[SingleShotMatcher] Step {step.step_number}: Fallback agent "
                    f"'{fallback_agent_id}' not found in registry — primaryAgent will be None."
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
            fallback_skills = [
                skill.get("id") or skill.get("name", "")
                for skill in fallback_agent.skills
            ]
            fallback_skills = [
                s for s in fallback_skills if s
            ]  # Filter out empty strings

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
    ) -> StepAgentMatch:
        """
        Build a StepAgentMatch for one step from the validated LLM data.

        If no valid agents remain after registry validation, triggers the
        fallback path.
        """
        raw_ranked = step_data.get("ranked_agents", [])
        skills = step_data.get("skills", [])
        step_justification = step_data.get("justification", "")

        # Execution order is determined by sequential step numbering only.
        # LLM-inferred depends_on is ignored to prevent circular dependency
        # errors at execution time.
        step.depends_on = None

        ranked = self._validate_and_build_ranked_list(
            step.step_number, raw_ranked, agents_by_id
        )

        if not ranked:
            logger.warning(
                f"[SingleShotMatcher] Step {step.step_number}: No valid agents remain after "
                f"registry validation — triggering fallback."
            )
            return self._build_fallback_match(
                step=step,
                agents_by_id=agents_by_id,
                tenant_config=tenant_config,
                reason="No valid agents in LLM ranking after registry validation",
            )

        # Primary = highest-ranked validated agent
        primary = ranked[0]

        # Secondaries: skip primary, apply tenant limits
        secondary_ranked: list[RankedAgent] = []
        if include_secondary and len(ranked) > 1:
            secondary_ranked = ranked[1 : max_secondary + 1]

        # Use the primary agent's configured skills instead of inferred skills
        agent_skills = []
        if primary.agent and primary.agent.skills:
            agent_skills = [
                skill.get("id") or skill.get("name", "")
                for skill in primary.agent.skills
            ]
            agent_skills = [s for s in agent_skills if s]  # Filter out empty strings

        return StepAgentMatch(
            step=step,
            agent=primary.agent,
            agent_match=primary.agent_match,
            ranked_agents=[primary] + secondary_ranked,
            skills=agent_skills,
            justification=step_justification or primary.agent_match.justification,
        )

    # ------------------------------------------------------------------
    # Agent dependency validation (post-LLM pass)
    # ------------------------------------------------------------------

    def _resolve_agent_dependencies(
        self,
        matches: list[StepAgentMatch],
        agents_by_id: dict[str, AgentRegistry],
        tenant_config,
    ) -> None:
        """
        Validate agent dependencies after LLM-based matching.

        Iterates through matches in step order. For each match, checks
        whether the primary agent's ``dependencies`` list (agent_ids that
        must appear in a preceding step) is satisfied. If not, promotes
        the next-best ranked agent whose own dependencies ARE satisfied.
        When no dependency-safe alternative exists, falls back to the
        tenant's configured fallback agent.

        Mutates *matches* in-place.
        """
        assigned_agent_ids: set[str] = set()

        for idx, match in enumerate(matches):
            if not match.agent:
                continue

            agent = match.agent
            deps = getattr(agent, "dependencies", None) or []

            if deps and not set(deps).issubset(assigned_agent_ids):
                missing = set(deps) - assigned_agent_ids
                logger.warning(
                    f"[SingleShotMatcher] Step {match.step.step_number}: "
                    f"Agent '{agent.agent_id}' has unmet dependencies {missing}. "
                    f"Searching ranked alternatives\u2026"
                )

                replaced = False
                for ranked in match.ranked_agents[1:]:
                    candidate = ranked.agent
                    if candidate is None:
                        continue
                    candidate_deps = getattr(candidate, "dependencies", None) or []
                    if not candidate_deps or set(candidate_deps).issubset(
                        assigned_agent_ids
                    ):
                        logger.info(
                            f"[SingleShotMatcher] Step {match.step.step_number}: "
                            f"Replacing '{agent.agent_id}' \u2192 '{candidate.agent_id}' "
                            f"(dependency-safe alternative, score={ranked.score:.2f})"
                        )
                        match.agent = candidate
                        match.agent_match = ranked.agent_match
                        match.justification = (
                            f"Promoted from secondary: original agent "
                            f"'{agent.agent_id}' has unmet dependencies {missing}"
                        )
                        # Update skills to reflect the new agent
                        if candidate.skills:
                            match.skills = [
                                skill.get("id") or skill.get("name", "")
                                for skill in candidate.skills
                                if skill.get("id") or skill.get("name", "")
                            ]
                        replaced = True
                        break

                if not replaced:
                    logger.warning(
                        f"[SingleShotMatcher] Step {match.step.step_number}: "
                        f"No dependency-safe alternative found for '{agent.agent_id}'. "
                        f"Falling back to tenant fallback agent."
                    )
                    fallback = self._build_fallback_match(
                        step=match.step,
                        agents_by_id=agents_by_id,
                        tenant_config=tenant_config,
                        reason=(
                            f"Agent '{agent.agent_id}' has unmet dependencies "
                            f"{missing} and no dependency-safe alternative exists"
                        ),
                    )
                    matches[idx] = fallback
                    match = fallback

            # Track assigned agent for downstream dependency checks
            if match.agent:
                assigned_agent_ids.add(match.agent.agent_id)

    # ------------------------------------------------------------------
    # Mutual dependency enforcement (Code Builder ↔ Deployer)
    # ------------------------------------------------------------------

    def _enforce_mutual_agent_dependencies(
        self,
        matches: list[StepAgentMatch],
        agents_by_id: dict[str, AgentRegistry],
        tenant_config,
        is_forward_eng: bool = False,
    ) -> None:
        """
        Enforce mutual co-dependency between Code Builder and Deployer.

        After all other matching and dependency resolution is complete,
        verify that both agents appear together or neither is present.

        Behaviour depends on ``is_forward_eng``:

        **Forward-eng (is_forward_eng=True):**
          If one is assigned but the other is NOT, force the missing agent
          into the plan by overriding the best-fit step:
          - Missing Deployer → assign to the LAST step after all Code Builder steps.
          - Missing Code Builder → assign to the FIRST step before Deployer.

        **Non-forward-eng (is_forward_eng=False):**
          If one is assigned without the other, remove the lone agent
          (replace with fallback). This is a safety net — in practice both
          are already filtered from the catalogue for non-forward-eng flows.

        Mutates *matches* in-place.
        """
        _CODEBUILDER = "codebuilder"
        _DEPLOYER = "deployer"

        codebuilder_indices: list[int] = []
        deployer_indices: list[int] = []

        for idx, match in enumerate(matches):
            if not match.agent:
                continue
            agent_id_lower = match.agent.agent_id.lower()
            if _CODEBUILDER in agent_id_lower:
                codebuilder_indices.append(idx)
            elif _DEPLOYER in agent_id_lower:
                deployer_indices.append(idx)

        has_codebuilder = len(codebuilder_indices) > 0
        has_deployer = len(deployer_indices) > 0

        # Both present — nothing to do
        if has_codebuilder and has_deployer:
            logger.info(
                "[SingleShotMatcher] Mutual dependency check: both Code Builder "
                "and Deployer present — OK"
            )
            return

        # Neither present — nothing to do
        if not has_codebuilder and not has_deployer:
            return

        # ── One present, one missing ─────────────────────────────────────
        if is_forward_eng:
            # Forward-eng: force the missing agent into the plan
            if has_codebuilder and not has_deployer:
                self._force_deployer_into_plan(
                    matches, codebuilder_indices, agents_by_id, tenant_config
                )
            elif has_deployer and not has_codebuilder:
                self._force_codebuilder_into_plan(
                    matches, deployer_indices, agents_by_id, tenant_config
                )
        else:
            # Non-forward-eng: remove the lone agent (safety net)
            if has_codebuilder and not has_deployer:
                logger.info(
                    "[SingleShotMatcher] Mutual dependency check: Code Builder assigned "
                    "without Deployer — removing Code Builder from %d step(s)",
                    len(codebuilder_indices),
                )
                for idx in codebuilder_indices:
                    matches[idx] = self._build_fallback_match(
                        step=matches[idx].step,
                        agents_by_id=agents_by_id,
                        tenant_config=tenant_config,
                        reason="Code Builder removed: Deployer not present in journey",
                    )
            elif has_deployer and not has_codebuilder:
                logger.info(
                    "[SingleShotMatcher] Mutual dependency check: Deployer assigned "
                    "without Code Builder — removing Deployer from %d step(s)",
                    len(deployer_indices),
                )
                for idx in deployer_indices:
                    matches[idx] = self._build_fallback_match(
                        step=matches[idx].step,
                        agents_by_id=agents_by_id,
                        tenant_config=tenant_config,
                        reason="Deployer removed: Code Builder not present in journey",
                    )

    def _force_deployer_into_plan(
        self,
        matches: list[StepAgentMatch],
        codebuilder_indices: list[int],
        agents_by_id: dict[str, AgentRegistry],
        tenant_config,
    ) -> None:
        """Force Deployer into the plan when Code Builder is present but Deployer is not."""
        _DEPLOYER = "deployer"

        # Find the deployer agent from the registry
        deployer_agent: AgentRegistry | None = None
        for agent in agents_by_id.values():
            if _DEPLOYER in agent.agent_id.lower():
                deployer_agent = agent
                break

        if not deployer_agent:
            logger.warning(
                "[SingleShotMatcher] Mutual dependency: Cannot force Deployer — "
                "agent not found in registry. Removing Code Builder instead."
            )
            for idx in codebuilder_indices:
                matches[idx] = self._build_fallback_match(
                    step=matches[idx].step,
                    agents_by_id=agents_by_id,
                    tenant_config=tenant_config,
                    reason="Code Builder removed: Deployer not available in registry",
                )
            return

        # Assign deployer to the LAST step (after all codebuilder steps)
        last_codebuilder_idx = max(codebuilder_indices)
        target_idx = None

        # Prefer the last step in the plan, or the step right after the last codebuilder
        if last_codebuilder_idx < len(matches) - 1:
            target_idx = len(matches) - 1
        else:
            # Codebuilder is the last step — use the one just before it if available
            # Actually, deployer must come AFTER codebuilder, so override the last step
            target_idx = last_codebuilder_idx

        deployer_match = AgentMatch(
            agent_card=None,
            match_score=1.0,
            matched_skills=[],
            justification="Forced assignment: Deployer required alongside Code Builder in forward-eng journey",
            score_breakdown={},
        )
        deployer_skills = []
        if deployer_agent.skills:
            deployer_skills = [
                skill.get("id") or skill.get("name", "")
                for skill in deployer_agent.skills
                if skill.get("id") or skill.get("name", "")
            ]

        matches[target_idx] = StepAgentMatch(
            step=matches[target_idx].step,
            agent=deployer_agent,
            agent_match=deployer_match,
            ranked_agents=[RankedAgent(agent=deployer_agent, agent_match=deployer_match, score=1.0)],
            skills=deployer_skills,
            justification="Forced assignment: Deployer required alongside Code Builder in forward-eng journey",
        )
        logger.info(
            "[SingleShotMatcher] Mutual dependency: Forced Deployer ('%s') into "
            "Step %s (last step) — Code Builder present without Deployer",
            deployer_agent.agent_id,
            matches[target_idx].step.step_number,
        )

    def _force_codebuilder_into_plan(
        self,
        matches: list[StepAgentMatch],
        deployer_indices: list[int],
        agents_by_id: dict[str, AgentRegistry],
        tenant_config,
    ) -> None:
        """Force Code Builder into the plan when Deployer is present but Code Builder is not."""
        _CODEBUILDER = "codebuilder"

        # Find the codebuilder agent from the registry
        codebuilder_agent: AgentRegistry | None = None
        for agent in agents_by_id.values():
            if _CODEBUILDER in agent.agent_id.lower():
                codebuilder_agent = agent
                break

        if not codebuilder_agent:
            logger.warning(
                "[SingleShotMatcher] Mutual dependency: Cannot force Code Builder — "
                "agent not found in registry. Removing Deployer instead."
            )
            for idx in deployer_indices:
                matches[idx] = self._build_fallback_match(
                    step=matches[idx].step,
                    agents_by_id=agents_by_id,
                    tenant_config=tenant_config,
                    reason="Deployer removed: Code Builder not available in registry",
                )
            return

        # Assign codebuilder to the step just BEFORE the first deployer
        first_deployer_idx = min(deployer_indices)
        target_idx = max(0, first_deployer_idx - 1)

        # If deployer is at index 0, we can't place codebuilder before it,
        # so swap: put codebuilder at 0, deployer stays where it is
        if first_deployer_idx == 0 and len(matches) > 1:
            target_idx = 0
            # Move deployer to the last step
            deployer_match_obj = matches[0]
            matches[0] = matches[-1]  # placeholder — will be overwritten below
            matches[-1] = deployer_match_obj

        codebuilder_match = AgentMatch(
            agent_card=None,
            match_score=1.0,
            matched_skills=[],
            justification="Forced assignment: Code Builder required alongside Deployer in forward-eng journey",
            score_breakdown={},
        )
        codebuilder_skills = []
        if codebuilder_agent.skills:
            codebuilder_skills = [
                skill.get("id") or skill.get("name", "")
                for skill in codebuilder_agent.skills
                if skill.get("id") or skill.get("name", "")
            ]

        matches[target_idx] = StepAgentMatch(
            step=matches[target_idx].step,
            agent=codebuilder_agent,
            agent_match=codebuilder_match,
            ranked_agents=[RankedAgent(agent=codebuilder_agent, agent_match=codebuilder_match, score=1.0)],
            skills=codebuilder_skills,
            justification="Forced assignment: Code Builder required alongside Deployer in forward-eng journey",
        )
        logger.info(
            "[SingleShotMatcher] Mutual dependency: Forced Code Builder ('%s') into "
            "Step %s — Deployer present without Code Builder",
            codebuilder_agent.agent_id,
            matches[target_idx].step.step_number,
        )

    # ------------------------------------------------------------------
    # Public interface
    # ------------------------------------------------------------------

    async def plan(
        self,
        tenant_id: str,
        steps: Sequence[WorkflowStep],
        *,
        model_override: str | None = None,
        matching_flags: dict | None = None,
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
            matching_flags: Optional dict of boolean flags controlling agent
                eligibility. Currently supported:
                - ``is_forward_eng``: When True, Code Builder and Deployer
                  agents are eligible. When False/absent they are excluded.

        Returns:
            HybridAgentMatcherResult with the same structure as HybridAgentMatcher.
        """
        if model_override:
            self.model_name = model_override

        # Load active agents for this tenant
        agents = self._agent_service.get_agents_by_tenant(tenant_id, active_only=True)
        if not agents:
            raise SingleShotAgentMatcherError(
                f"No active agents available for tenant: {tenant_id}"
            )

        # ── Flag-based agent filtering ────────────────────────────────────
        # For forward-eng: restrict catalogue to ONLY the allowed set so the
        # LLM cannot assign any agent outside the forward-eng pipeline.
        # For all other flows: exclude the gated agents entirely.
        _flags = matching_flags or {}
        _is_forward_eng = _flags.get("is_forward_eng", False)
        _has_figma_url = _flags.get("has_figma_url", False)

        # Agents that must never appear in non-forward-eng journeys
        _FORWARD_ENG_GATED_AGENTS = {"codebuilder", "deployer", "figma-processor"}

        if _is_forward_eng:
            _allowed_ids = set(
                self._FWD_ENG_AGENTS_WITH_FIGMA
                if _has_figma_url
                else self._FWD_ENG_AGENTS_WITHOUT_FIGMA
            )
            _before_count = len(agents)
            agents = [a for a in agents if a.agent_id in _allowed_ids]
            logger.info(
                "[SingleShotMatcher] is_forward_eng=True, has_figma_url=%s — "
                "catalogue restricted to %d forward-eng agents %s (from %d total)",
                _has_figma_url,
                len(agents),
                sorted(_allowed_ids),
                _before_count,
            )
        else:
            _before_count = len(agents)
            agents = [
                a for a in agents
                if not any(
                    gated in a.agent_id.lower()
                    for gated in _FORWARD_ENG_GATED_AGENTS
                )
            ]
            _filtered_count = _before_count - len(agents)
            if _filtered_count:
                logger.info(
                    "[SingleShotMatcher] is_forward_eng=False — forward-eng gated "
                    "agents excluded %d agent(s) from catalogue",
                    _filtered_count,
                )

        agents_by_id: dict[str, AgentRegistry] = {a.agent_id: a for a in agents}

        # Load tenant config
        tenant_config = self._tenant_repo.get_tenant_config(tenant_id)
        if not tenant_config:
            raise SingleShotAgentMatcherError(f"Tenant not found: {tenant_id}")

        max_secondary = getattr(tenant_config, "max_secondary_agents", 3)
        include_secondary = getattr(tenant_config, "enable_secondary_agents", True)
        # Ask the LLM for primary + all secondaries in one shot
        num_agents_to_rank = 1 + max_secondary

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
                steps, agents, tenant_config, num_agents_to_rank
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
                )

            inferred_skills_map[step.step_number] = match.skills or []

            # Log outcome
            if match.agent:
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

        # ----------------------------------------------------------------
        # Post-LLM pass: validate agent dependencies
        # ----------------------------------------------------------------
        self._resolve_agent_dependencies(matches, agents_by_id, tenant_config)

        # ----------------------------------------------------------------
        # Post-LLM pass: enforce Code Builder ↔ Deployer mutual dependency
        # ----------------------------------------------------------------
        self._enforce_mutual_agent_dependencies(
            matches, agents_by_id, tenant_config, is_forward_eng=_is_forward_eng
        )

        return HybridAgentMatcherResult(
            matches=matches,
            raw_llm_response=raw_content,
            inferred_skills_map=inferred_skills_map,
        )


__all__ = ["SingleShotAgentMatcher", "SingleShotAgentMatcherError"]
