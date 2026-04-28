"""
Hybrid Agent Matcher
====================

Combines LLM-based skill inference with A2A capability-based matching.

Flow:
1. LLM infers required skills from workflow step descriptions
2. A2A Client Agent scores agents based on capability matching
3. Returns best agent for each step with scoring justification

This approach is more robust than pure LLM matching because:
- LLM handles natural language understanding (what skills are needed)
- A2A scoring provides deterministic, explainable matching logic
"""

from __future__ import annotations

import json
import logging
import os
from typing import Any, Dict, List, Optional, Sequence

from agent_matching.agent_matching_models import (
    HybridAgentMatcherError,
    HybridAgentMatcherResult,
    StepAgentMatch,
    WorkflowStep,
)
from core.mcp_connector import MCPConnector
from models.agent_registry import AgentRegistry
from models.chat_completion import ChatCompletionRequest, ChatMessage
from repositories.tenant_config_repository import TenantConfigRepository
from services.agent_registry_service import (
    AgentRegistryService,
    get_agent_registry_service,
)
from agent_matching.a2a.a2a_client_agent import (
    A2AClientAgent,
    TaskRequirements,
    AgentMatch,
)

from prompts.skill_inference import SKILL_INFERENCE_PROMPT

logger = logging.getLogger(__name__)


class HybridAgentMatcher:
    """
    Hybrid agent matcher combining LLM skill inference with A2A capability matching.

    This matcher uses a two-stage approach:
    1. **LLM Stage**: Infer required skills from workflow steps
    2. **A2A Stage**: Match agents using capability-based scoring

    Benefits:
    - LLM handles natural language understanding
    - A2A provides deterministic, explainable scoring
    - Semantic keyword expansion for better matching
    - Score-based ranking with justifications
    """

    # Imported from prompts module for single source of truth
    SKILL_INFERENCE_PROMPT = SKILL_INFERENCE_PROMPT

    def __init__(
        self,
        agent_registry_service: Optional[AgentRegistryService] = None,
        tenant_repository: Optional[TenantConfigRepository] = None,
        model_name: str = os.getenv("CHAT_MODEL", "gpt-5-mini"),
        min_match_score: float = 0.3,
    ) -> None:
        """
        Initialize the Hybrid Agent Matcher.

        Args:
            agent_registry_service: Service for agent registry access
            tenant_repository: Repository for tenant configurations
            model_name: LLM model for skill inference
            min_match_score: Minimum score threshold for agent matching
        """
        self._agent_service = agent_registry_service or get_agent_registry_service()
        self._tenant_repo = tenant_repository or TenantConfigRepository()
        self.model_name = model_name
        self._min_match_score = min_match_score

        # Initialize A2A client for capability-based matching
        self._a2a_client = A2AClientAgent(min_match_score=min_match_score)

    def _get_all_skills(self, agents: Sequence[AgentRegistry]) -> List[Dict[str, str]]:
        """Extract all unique skills from agents."""
        skills_map = {}
        for agent in agents:
            if agent.skills:
                for skill in agent.skills:
                    skill_id = skill.get("id") or skill.get("name", "")
                    if skill_id and skill_id not in skills_map:
                        skills_map[skill_id] = {
                            "id": skill_id,
                            "name": skill.get("name", skill_id),
                            "description": skill.get("description", ""),
                        }
        return list(skills_map.values())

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
                "[HybridMatcher] Excluded %d agent(s) via tenant exclusion list: %s",
                len(excluded_matches),
                ", ".join(excluded_matches),
            )

        return filtered_agents

    async def _infer_skills_with_llm(
        self,
        steps: Sequence[WorkflowStep],
        all_skills: List[Dict[str, str]],
        tenant_config,
    ) -> Dict[str, List[str]]:
        """
        Use LLM to infer required skills for each workflow step.

        Args:
            steps: Workflow steps
            all_skills: Available skills from agent registry
            tenant_config: Tenant configuration for LiteLLM

        Returns:
            Dictionary mapping step_number to list of inferred skills
        """
        # Format available skills for LLM
        skills_list = [
            f"- {s['id']}: {s['name']}"
            + (f" - {s['description']}" if s.get("description") else "")
            for s in all_skills
        ]
        skills_str = (
            "\n".join(skills_list) if skills_list else "(No skills currently available)"
        )

        # Format steps for LLM
        steps_list = [
            f"Step {s.step_number}: {s.name}\n  Description: {s.description or 'N/A'}"
            for s in steps
        ]
        steps_str = "\n\n".join(steps_list)

        # Build LLM request with both available skills and workflow steps
        prompt = self.SKILL_INFERENCE_PROMPT.format(skills=skills_str, steps=steps_str)

        request = ChatCompletionRequest(
            model=self.model_name,
            messages=[ChatMessage(role="user", content=prompt)],
            temperature=0.2,
            max_tokens=2048,
        )

        connector = MCPConnector(tenant_config=tenant_config)

        try:
            response = await connector.chat_completion(request)

            # Extract content
            content = ""
            if response.choices:
                choice = response.choices[0]
                if hasattr(choice, "message") and choice.message:
                    content = choice.message.content or ""
        except Exception as e:
            logger.error(
                f"[HybridMatcher] LLM call failed: {type(e).__name__}: {str(e)}"
            )
            logger.error(
                f"[HybridMatcher] Model: {self.model_name}, Proxy: {tenant_config.litellm_proxy_url}"
            )
            return {}

        # Parse JSON — handle prose preamble, markdown fences, or bare JSON
        import re as _re

        try:
            cleaned = content.strip()

            # Strategy 1: Extract from ```json ... ``` code fence
            fence_match = _re.search(r"```(?:json)?\s*(\{[\s\S]*?\})\s*```", cleaned)
            if fence_match:
                inferred_map = json.loads(fence_match.group(1))
                return inferred_map

            # Strategy 2: Find first { ... } block (handles prose before/after JSON)
            brace_match = _re.search(r"(\{[\s\S]*\})", cleaned)
            if brace_match:
                inferred_map = json.loads(brace_match.group(1))
                return inferred_map

            # Strategy 3: Direct parse (in case it's already clean JSON)
            inferred_map = json.loads(cleaned)
            return inferred_map
        except json.JSONDecodeError as e:
            logger.error(f"[HybridMatcher] Failed to parse LLM response as JSON: {e}")
            logger.debug(f"[HybridMatcher] Raw LLM content: {content[:500]}")
            return {}

    def _create_fallback_match(
        self,
        agent: AgentRegistry,
        justification: str,
    ) -> AgentMatch:
        """Create an AgentMatch for a fallback agent assignment with perfect score."""
        return AgentMatch(
            agent_card=None,
            match_score=1.0,
            matched_skills=[],
            justification=justification,
        )

    def _match_with_a2a(
        self,
        step: WorkflowStep,
        inferred_skills: List[str],
        agents: Sequence[AgentRegistry],
        enable_fallback: bool = True,
        fallback_agent_id: Optional[str] = None,
    ) -> Optional[StepAgentMatch]:
        """
        Match a workflow step to best agent using direct skill matching.
        Automatically assigns fallback agent if no suitable match found and fallback is enabled.

        Args:
            step: Workflow step
            inferred_skills: Skills inferred by LLM
            agents: Available agents
            enable_fallback: Whether to use fallback agent when matching fails
            fallback_agent_id: Specific agent ID to use as fallback (from tenant config)

        Returns:
            StepAgentMatch with best agent, or fallback agent if no match and enabled
        """
        # Identify fallback agent from tenant configuration
        fallback_agent = None
        if enable_fallback:
            if fallback_agent_id:
                fallback_agent = next(
                    (agent for agent in agents if agent.agent_id == fallback_agent_id),
                    None,
                )
                if fallback_agent:
                    logger.info(
                        f"[HybridMatcher] Using tenant-configured fallback agent: {fallback_agent_id}"
                    )
                else:
                    logger.warning(
                        f"[HybridMatcher] Fallback agent enabled but configured agent_id '{fallback_agent_id}' not found in registry"
                    )
            else:
                logger.info(
                    f"[HybridMatcher] Fallback agent enabled but no fallback_agent_id configured for tenant"
                )

        # Check if any inferred skills are available in agent registry
        if not inferred_skills:
            logger.warning(
                f"[HybridMatcher] No skills inferred for step {step.step_number}"
            )
            if fallback_agent:
                logger.info(
                    f"[HybridMatcher] Assigning fallback agent: {fallback_agent.agent_id}"
                )
                justification = "Fallback agent assigned: No skills inferred by LLM"
                return StepAgentMatch(
                    step=step,
                    agent=fallback_agent,
                    agent_match=self._create_fallback_match(
                        fallback_agent, justification
                    ),
                    skills=[],
                    justification=justification,
                )
            return StepAgentMatch(
                step=step,
                agent=None,
                agent_match=None,
                skills=[],
                justification="No skills inferred by LLM",
            )

        # Find agents that have matching skills
        matching_agents = []
        for agent in agents:
            if not agent.skills:
                continue

            agent_skill_ids = set()
            for skill in agent.skills:
                skill_id = skill.get("id") or skill.get("name", "")
                if skill_id:
                    agent_skill_ids.add(skill_id)

            # Check how many inferred skills this agent has
            matched_skills = [
                skill for skill in inferred_skills if skill in agent_skill_ids
            ]

            if matched_skills:
                matching_agents.append(
                    {
                        "agent": agent,
                        "matched_skills": matched_skills,
                        "match_count": len(matched_skills),
                    }
                )

        # No matching agents found
        if not matching_agents:
            logger.warning(
                f"[HybridMatcher] No matching skills found in agent registry for step {step.step_number}. "
                f"Inferred: {inferred_skills}"
            )
            if fallback_agent:
                logger.info(
                    f"[HybridMatcher] Assigning fallback agent: {fallback_agent.agent_id}"
                )
                justification = f"Fallback agent assigned: No agents with matching skills for {', '.join(inferred_skills)}"
                return StepAgentMatch(
                    step=step,
                    agent=fallback_agent,
                    agent_match=self._create_fallback_match(
                        fallback_agent, justification
                    ),
                    skills=inferred_skills,
                    justification=justification,
                )
            return StepAgentMatch(
                step=step,
                agent=None,
                agent_match=None,
                skills=inferred_skills,
                justification="No agents with matching skills available in registry",
            )

        # Pick the agent with most matched skills (simple greedy matching)
        best_match = max(matching_agents, key=lambda x: x["match_count"])
        matched_agent = best_match["agent"]
        matched_skills = best_match["matched_skills"]

        # Calculate match percentage
        match_percentage = len(matched_skills) / len(inferred_skills)

        # Check if match percentage meets 75% threshold
        if match_percentage < 0.75:
            logger.warning(
                f"[HybridMatcher] Match percentage {match_percentage:.1%} below 75% threshold for step {step.step_number}. "
                f"Matched {len(matched_skills)}/{len(inferred_skills)} skills"
            )
            if fallback_agent:
                logger.info(
                    f"[HybridMatcher] Assigning fallback agent: {fallback_agent.agent_id}"
                )
                justification = f"Fallback agent assigned: Insufficient skill match {len(matched_skills)}/{len(inferred_skills)} ({match_percentage:.1%}) - requires ≥75%"
                return StepAgentMatch(
                    step=step,
                    agent=fallback_agent,
                    agent_match=self._create_fallback_match(
                        fallback_agent, justification
                    ),
                    skills=inferred_skills,
                    justification=justification,
                )
            return StepAgentMatch(
                step=step,
                agent=None,
                agent_match=None,
                skills=inferred_skills,
                justification=f"Insufficient skill match: {len(matched_skills)}/{len(inferred_skills)} ({match_percentage:.1%}) - requires ≥75%",
            )

        logger.info(
            f"[HybridMatcher] Direct match for step {step.step_number}: "
            f"agent={matched_agent.agent_id}, match={match_percentage:.1%}"
        )
        logger.info(f"[HybridMatcher]   Inferred skills: {inferred_skills}")
        logger.info(f"[HybridMatcher]   Matched skills: {matched_skills}")

        justification = f"Matched {len(matched_skills)}/{len(inferred_skills)} skills ({match_percentage:.1%}): {', '.join(matched_skills)}"

        return StepAgentMatch(
            step=step,
            agent=matched_agent,
            agent_match=self._create_fallback_match(matched_agent, justification),
            skills=inferred_skills,
            justification=justification,
        )

    async def plan(
        self,
        tenant_id: str,
        steps: Sequence[WorkflowStep],
        *,
        model_override: Optional[str] = None,
    ) -> HybridAgentMatcherResult:
        """
        Plan agent assignments using hybrid LLM + A2A matching.

        Flow:
        1. Get all active agents and their skills
        2. Use LLM to infer required skills for each step
        3. For each step, use A2A to find best matching agent
        4. Return matches with scores and justifications

        Args:
            tenant_id: Tenant identifier for LiteLLM configuration
            steps: Sequence of workflow steps to match
            model_override: Optional model name override

        Returns:
            HybridAgentMatcherResult with matches and diagnostics
        """
        # Get tenant config first (used by exclusion/fallback controls)
        tenant_config = self._tenant_repo.get_tenant_config(tenant_id)
        if not tenant_config:
            raise HybridAgentMatcherError(f"Tenant not found: {tenant_id}")

        # Get active agents
        agents = self._agent_service.get_all_agents(active_only=True)
        agents = self._apply_agent_exclusions(agents, tenant_config)
        if not agents:
            raise HybridAgentMatcherError(
                "No active agents available for matching after applying exclusion list"
            )

        # Extract all unique skills
        all_skills = self._get_all_skills(agents)

        # Stage 1: LLM infers skills
        model = model_override or self.model_name
        inferred_skills_map = await self._infer_skills_with_llm(
            steps, all_skills, tenant_config
        )

        logger.info(f"[HybridMatcher] ===== LLM SKILL INFERENCE RESULTS =====")
        logger.info(
            f"[HybridMatcher] Total steps: {len(steps)}, Skills inferred for: {len(inferred_skills_map)} steps"
        )
        logger.info(
            f"[HybridMatcher] Fallback agent enabled: {tenant_config.enable_fallback_agent}"
        )
        if tenant_config.enable_fallback_agent and tenant_config.fallback_agent_id:
            logger.info(
                f"[HybridMatcher] Fallback agent ID: {tenant_config.fallback_agent_id}"
            )
        for step_num, skills in inferred_skills_map.items():
            logger.info(f"[HybridMatcher]   {step_num}: {skills}")

        # Stage 2: Match agents with fallback control
        enable_fallback = getattr(tenant_config, "enable_fallback_agent", True)
        fallback_agent_id = getattr(tenant_config, "fallback_agent_id", None)
        matches: List[StepAgentMatch] = []
        for step in steps:
            step_skills = inferred_skills_map.get(step.step_number, [])
            logger.info(
                f"[HybridMatcher] Processing step {step.step_number}: {len(step_skills)} skills inferred -> {step_skills}"
            )

            match = self._match_with_a2a(
                step,
                step_skills,
                agents,
                enable_fallback=enable_fallback,
                fallback_agent_id=fallback_agent_id,
            )
            if match:
                matches.append(match)
            else:
                # No match found, create unassigned entry. This is dead code currently because _match_with_a2a always returns a StepAgentMatch, but we keep it for safety.
                matches.append(
                    StepAgentMatch(
                        step=step,
                        agent=None,
                        agent_match=None,
                        inferred_skills=step_skills,
                        justification="No suitable agent found",
                    )
                )

        return HybridAgentMatcherResult(
            matches=matches,
            raw_llm_response="",  # Could store for debugging
            inferred_skills_map=inferred_skills_map,
        )


__all__ = [
    "HybridAgentMatcher",
]
