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
from models.tenant_config import ScoringWeights, UserScoringOverrides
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
# Prompt template and criteria (centralised in prompts module)
# ---------------------------------------------------------------------------

from prompts.agent_ranking import (  # noqa: E402
    AGENT_RANKING_PROMPT,
    SCORING_CRITERIA_LABELS,
)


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
    ) -> None:
        self._agent_service = agent_registry_service or get_agent_registry_service()
        self._tenant_repo = tenant_repository or TenantConfigRepository()
        self.model_name = model_name or os.getenv("AGENT_MATCHING_MODEL", "sonnet-4-5")

    # ------------------------------------------------------------------
    # Prompt builders
    # ------------------------------------------------------------------

    @staticmethod
    def _build_scoring_criteria_table(scoring_weights: ScoringWeights) -> str:
        """Build a markdown table of scoring criteria from tenant-configured weights.

        Only criteria with weight > 0 are included so the LLM focuses on what
        the tenant actually cares about.
        """
        weights_dict = scoring_weights.model_dump()
        lines: list[str] = [
            "| Criterion                    | Weight | Agent Field Evaluated |",
            "|------------------------------|--------|-----------------------|",
        ]
        for key, (label, field_desc) in SCORING_CRITERIA_LABELS.items():
            weight = weights_dict.get(key, 0.0)
            if weight > 0:
                pct = int(round(weight * 100))
                lines.append(f"| {label:<28} | {pct:>4}%  | {field_desc} |")
        return "\n".join(lines)

    @staticmethod
    def _calculate_cost_efficiency(agent: AgentRegistry) -> float:
        """Calculate cost efficiency score for an agent based on pricing.
        
        Formula: base_score = 1.0 - min(1.0, (ratePerRequest * 1000 + ratePerToken * 50000) / 2.0)
        Free trial bonus: +0.1 (capped at 1.0)
        
        Returns a score between 0.0 and 1.0 where higher means more cost-efficient.
        """
        try:
            pricing = agent.agent_card.get("pricing", {}) if agent.agent_card else {}
            rate_per_request = pricing.get("ratePerRequest", 0.001)
            rate_per_token = pricing.get("ratePerToken", 0.00002)
            free_trial = pricing.get("freeTrialAvailable", False)
            
            # Calculate base cost score (normalized, inverted so lower cost = higher score)
            combined_cost = (rate_per_request * 1000 + rate_per_token * 50000) / 2.0
            base_score = 1.0 - min(1.0, combined_cost)
            
            # Apply free trial bonus
            final_score = base_score
            if free_trial:
                final_score = min(1.0, base_score + 0.1)
            
            return round(final_score, 3)
        except (AttributeError, KeyError, TypeError) as exc:
            logger.warning(
                f"[SingleShotMatcher] Failed to calculate cost efficiency for "
                f"agent {agent.agent_id}: {exc}. Using default score 0.5"
            )
            return 0.5

    @staticmethod
    def _build_agent_catalogue(agents: Sequence[AgentRegistry]) -> str:
        """Render the agent registry as a structured text block for the prompt."""
        lines: list[str] = []
        for agent in agents:
            lines.append(f"### Agent ID: {agent.agent_id}")
            lines.append(f"  Name        : {agent.agent_name}")
            lines.append(f"  Type        : {agent.agent_type}")
            lines.append(f"  Provider    : {agent.provider}")
            
            # Calculate and include cost efficiency score
            cost_efficiency = SingleShotAgentMatcher._calculate_cost_efficiency(agent)
            lines.append(f"  Cost Efficiency Score: {cost_efficiency}")
            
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
        scoring_weights: ScoringWeights,
    ) -> str:
        """Make the single LLM call and return the raw response string."""
        agent_catalogue = self._build_agent_catalogue(agents)
        steps_text = self._build_steps_text(steps)

        # Build scoring criteria table from tenant-configured weights
        scoring_table = self._build_scoring_criteria_table(scoring_weights)

        prompt = AGENT_RANKING_PROMPT.format(
            scoring_criteria_table=scoring_table,
            agents=agent_catalogue,
            steps=steps_text,
            num_agents_to_rank=num_agents_to_rank,
        )

        # Dynamic max_tokens: enough for all steps x agents (agent_id + score + skill ids) with 30% buffer.
        # Per-step and per-agent justifications are removed from the prompt schema, so output is leaner.
        # Avoids over-reserving the 4096 default which wastes LiteLLM generation budget.
        # Formula: num_steps * num_agents_to_rank * ~28 tokens per entry * 1.3 buffer, rounded to 256
        _raw = int(len(steps) * num_agents_to_rank * 28 * 1.3)
        _max_tokens = max(512, ((_raw + 255) // 256) * 256)  # ceil to next 256, minimum 512
        logger.debug(
            f"[SingleShotMatcher] Dynamic max_tokens={_max_tokens} "
            f"({len(steps)} steps x {num_agents_to_rank} agents)"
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

    # ------------------------------------------------------------------
    # Validation
    # ------------------------------------------------------------------

    @staticmethod
    def _validate_scoring_weights(weights: ScoringWeights) -> None:
        """
        Validate scoring weights sum to 1.0 at runtime.

        This is a defence-in-depth check complementing the Pydantic
        ``model_validator`` on ``ScoringWeights``.  It raises a
        ``SingleShotAgentMatcherError`` if the weights are invalid and
        logs the validated sum on success.
        """
        weight_values = weights.model_dump()
        total = sum(weight_values.values())
        if not (0.999 <= total <= 1.001):
            breakdown = ", ".join(f"{k}={v}" for k, v in weight_values.items())
            raise SingleShotAgentMatcherError(
                f"Scoring weights must sum to 1.0 (100%). "
                f"Current sum: {total:.4f}. Weights: {breakdown}"
            )
        logger.info(
            f"[SingleShotMatcher] Scoring weights validated (sum={total:.4f}): "
            + ", ".join(f"{k}={int(v*100)}%" for k, v in weight_values.items())
        )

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
    ) -> StepAgentMatch:
        """
        Build a StepAgentMatch for one step from the validated LLM data.

        If no valid agents remain after registry validation, triggers the
        fallback path.
        """
        raw_ranked = step_data.get("ranked_agents", [])
        skills = step_data.get("skills", [])
        step_justification = step_data.get("justification", "")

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
            agent_skills = [skill.get("id") or skill.get("name", "") for skill in primary.agent.skills]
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
    # Public interface
    # ------------------------------------------------------------------

    async def plan(
        self,
        tenant_id: str,
        steps: Sequence[WorkflowStep],
        *,
        model_override: str | None = None,
        user_scoring_overrides: Optional[UserScoringOverrides] = None,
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
            user_scoring_overrides: Optional per-request scoring weight overrides.
        Returns:
            HybridAgentMatcherResult with the same structure as HybridAgentMatcher.
        """
        if model_override:
            self.model_name = model_override

        # Load active agents
        agents = self._agent_service.get_all_agents(active_only=True)
        if not agents:
            raise SingleShotAgentMatcherError("No active agents available for matching")

        agents_by_id: dict[str, AgentRegistry] = {a.agent_id: a for a in agents}

        # Load tenant config
        tenant_config = self._tenant_repo.get_tenant_config(tenant_id)
        if not tenant_config:
            raise SingleShotAgentMatcherError(f"Tenant not found: {tenant_id}")

        max_secondary = getattr(tenant_config, "max_secondary_agents", 3)
        include_secondary = getattr(tenant_config, "enable_secondary_agents", True)
        
        # Load and validate scoring weights
        scoring_weights = getattr(tenant_config, "scoring_weights", None) or ScoringWeights()
        
        if user_scoring_overrides:
            try:
                scoring_weights = scoring_weights.merge_with_overrides(user_scoring_overrides)
                logger.info(
                    "[SingleShotMatcher] User scoring overrides applied (replacing tenant weights): "
                    + ", ".join(
                        f"{k}={v}" for k, v in user_scoring_overrides.model_dump().items()
                    )
                )
            except (ValueError, Exception) as exc:
                raise SingleShotAgentMatcherError(
                    f"Invalid user scoring overrides — merged weights must sum to 1.0: {exc}"
                )
        self._validate_scoring_weights(scoring_weights)
        
        # Stash effective weights on tenant_config so _call_llm picks them up
        tenant_config.scoring_weights = scoring_weights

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
                steps, agents, tenant_config, num_agents_to_rank, scoring_weights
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

        return HybridAgentMatcherResult(
            matches=matches,
            raw_llm_response=raw_content,
            inferred_skills_map=inferred_skills_map,
        )


__all__ = ["SingleShotAgentMatcher", "SingleShotAgentMatcherError"]
