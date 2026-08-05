"""
Workflow matching service that maps workflow steps to registry agents
using single-shot LLM agent matching.
"""

from __future__ import annotations

import logging
import os
from typing import Any, Dict, List, Optional, Sequence

from agent_matching.agent_matching_models import (
    HybridAgentMatcherResult,
    HybridAgentMatcherError,
    StepAgentMatch,
    WorkflowStep,
)
from agent_matching.single_shot_agent_matcher import SingleShotAgentMatcher
from repositories.tenant_config_repository import TenantConfigRepository
from services.agent_registry_service import (
    AgentRegistryService,
    get_agent_registry_service,
)

# Agent matching strategy: "single_shot" (default) or "hybrid"
AGENT_MATCHING_STRATEGY = os.getenv("AGENT_MATCHING_STRATEGY", "single_shot").lower()


def _explicit_primary_agent_id(
    matching_flags: Optional[Dict[str, Any]],
) -> Optional[str]:
    if (matching_flags or {}).get("pin_medical_medicine_agent"):
        return "medical-medicine-async-001"
    return None

logger = logging.getLogger(__name__)


class WorkflowMatchingService:
    """Service wrapper exposing workflow-to-agent matching operations."""

    def __init__(self, agent_registry_service: Optional[AgentRegistryService] = None):
        self._agent_registry_service = (
            agent_registry_service or get_agent_registry_service()
        )
        self._single_shot_matcher: Optional[SingleShotAgentMatcher] = None
        self._hybrid_matcher = None  # Lazy-loaded when AGENT_MATCHING_STRATEGY=hybrid

    @staticmethod
    def _serialise_agent_metadata(agent) -> Optional[Dict[str, Any]]:
        """Convert agent registry model to full metadata dictionary."""
        if not agent:
            return None

        return {
            # Core Identity
            "agentId": agent.agent_id,
            "agentName": agent.agent_name,
            "agentType": agent.agent_type,
            "provider": agent.provider,
            # Agent Card (A2A Protocol)
            "agentCard": agent.agent_card,
            # Runtime Configuration
            "runtime": agent.runtime,
            # Capabilities & Skills
            "skills": agent.skills,
            "supportedInputModes": agent.supported_input_modes,
            "supportedOutputModes": agent.supported_output_modes,
            # Metadata
            "description": agent.description,
            "version": agent.version,
            "tags": agent.tags,
            "marketplaceInfo": agent.marketplace_info,
            # Status
            "isActive": agent.is_active,
            "createdAt": agent.created_at.isoformat() if agent.created_at else None,
            "updatedAt": agent.updated_at.isoformat() if agent.updated_at else None,
        }

    @staticmethod
    def _serialise_match(match: StepAgentMatch) -> Dict[str, Any]:
        """Convert a match result into a JSON-serialisable dictionary (legacy method)."""
        agent = match.agent
        return {
            "phase": match.step.phase,
            "SubPhase": match.step.sub_phase,
            "stepNumber": match.step.step_number,
            "stepName": match.step.name,
            "matchedAgentId": agent.agent_id if agent else None,
            "matchedAgentName": agent.agent_name if agent else None,
            "matchedAgentProvider": agent.provider if agent else None,
            "justification": match.justification,
        }

    def _get_single_shot_matcher(
        self, model_name: Optional[str] = None
    ) -> SingleShotAgentMatcher:
        """
        Get or create the single-shot matcher instance.

        Agent matching always uses AGENT_MATCHING_MODEL, independently of the
        model selected for the workflow request in the UI.
        """
        effective_model = os.getenv("AGENT_MATCHING_MODEL")
        if not effective_model:
            raise ValueError("AGENT_MATCHING_MODEL environment variable is required")

        # Only create new matcher if none exists or model has changed
        if (
            self._single_shot_matcher is None
            or self._single_shot_matcher.model_name != effective_model
        ):
            self._single_shot_matcher = SingleShotAgentMatcher(
                agent_registry_service=self._agent_registry_service,
                model_name=effective_model,
            )
        return self._single_shot_matcher

    def _get_hybrid_matcher(self, model_name: Optional[str] = None):
        """Get or create the hybrid (LLM + A2A) matcher instance."""
        from agent_matching.hybrid_agent_matcher import HybridAgentMatcher

        effective_model = os.getenv("AGENT_MATCHING_MODEL")
        if not effective_model:
            raise ValueError("AGENT_MATCHING_MODEL environment variable is required")
        if (
            self._hybrid_matcher is None
            or self._hybrid_matcher.model_name != effective_model
        ):
            self._hybrid_matcher = HybridAgentMatcher(
                agent_registry_service=self._agent_registry_service,
                model_name=effective_model,
            )
        return self._hybrid_matcher

    # Map of skill name → primary agent id to pin for every step matched
    # under that skill. Built from DocumentProcessor._SKILL_REGISTRY so
    # adding a new skill with a pinned_agent is a single-place change.
    @staticmethod
    def _get_pinned_agent_map() -> Dict[str, str]:
        from services.document_processor import DocumentProcessor

        return DocumentProcessor.get_pinned_agent_map()

    @staticmethod
    def _get_pinned_agent_overrides_map() -> Dict[str, Dict[str, str]]:
        from services.document_processor import DocumentProcessor

        return DocumentProcessor.get_pinned_agent_overrides_map()

    async def get_serialised_matches_from_json_hybrid(
        self,
        workflow_payload: Sequence[Dict[str, Any]],
        *,
        tenant_id: str,
        model_name: Optional[str] = None,
        active_skill: Optional[str] = None,
        matching_flags: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Return serialisable matches using single-shot LLM agent matching.

        A single LLM call receives the full agent catalogue and all workflow
        steps. The model simultaneously infers relevant skills and produces a
        ranked agent list per step. Model used: AGENT_MATCHING_MODEL env var.

        When AGENT_MATCHING_STRATEGY=hybrid, uses HybridAgentMatcher instead
        (two-stage: LLM skill inference + A2A capability scoring).

        ``active_skill`` is the name of the domain skill the request was
        routed to (set by ``DocumentProcessor`` — e.g. ``"itsm_engineering"``).
        When the skill maps to a pinned primary agent in
        ``_SKILL_TO_PINNED_PRIMARY_AGENT``, every step's ``primaryAgent``
        is overridden to that agent id.

        ``matching_flags`` is an optional dict of boolean flags that control
        agent eligibility filtering before the LLM call. Currently supported:
        - ``is_forward_eng`` (bool): When True, Code Builder and Deployer
          agents are eligible. When False/absent they are excluded.
                - ``pin_medical_medicine_agent`` (bool): Assign every step to the
                    explicitly requested Medical Medicine Agent.
        """
        # Route to hybrid matcher if configured
        if AGENT_MATCHING_STRATEGY == "hybrid":
            return await self._get_serialised_matches_hybrid(
                workflow_payload, tenant_id=tenant_id, model_name=model_name
            )

        steps = [WorkflowStep.from_dict(step) for step in workflow_payload]
        matcher = self._get_single_shot_matcher(model_name)

        # Fetch tenant config once (used by matcher and for secondary agent filtering)
        tenant_config = None
        try:
            tenant_config_repo = TenantConfigRepository()
            tenant_config = tenant_config_repo.get_tenant_config(tenant_id)

            # If tenant config not found, matcher.plan() will raise HybridAgentMatcherError
            if not tenant_config:
                raise HybridAgentMatcherError(f"Tenant not found: {tenant_id}")

            result: HybridAgentMatcherResult = await matcher.plan(
                tenant_id=tenant_id,
                steps=steps,
                matching_flags=matching_flags,
            )
        except HybridAgentMatcherError:
            raise
        except Exception as e:
            # Handle unexpected repository errors
            logger.error(
                f"Failed to fetch tenant config for {tenant_id}: {type(e).__name__} - {str(e)}"
            )
            raise HybridAgentMatcherError(
                f"Tenant configuration retrieval failed: {str(e)}"
            )

        # Determine which secondary agents to include based on tenant config
        def get_secondary_agents(match):
            if not tenant_config or not tenant_config.enable_secondary_agents:
                return []

            secondary = []
            if match.ranked_agents:
                # Skip primary agent (index 0) and apply filters
                for ranked in match.ranked_agents[1:]:
                    # Check max_secondary_agents limit
                    if len(secondary) >= tenant_config.max_secondary_agents:
                        break

                    if not ranked.agent:
                        continue

                    # Slim payload: only carry agentId; full details hydrated from
                    # registry at execution time or via GET /v1/agents/{agent_id}
                    secondary.append(
                        {
                            "agentId": ranked.agent.agent_id,
                            "score": ranked.score,
                        }
                    )

            # Log filtered secondary agents
            if secondary:
                logger.info(
                    f"[WorkflowMatcher] Step {match.step.step_number}: Filtered secondary agents (max={tenant_config.max_secondary_agents}):"
                )
                for idx, agent_info in enumerate(secondary, 1):
                    logger.info(
                        f"[WorkflowMatcher]   SECONDARY-{idx}: {agent_info['agentId']} (score={agent_info['score']:.2f})"
                    )

            return secondary

        # ── Skill-based primary agent pin ──────────────────────────────
        # When the active skill (e.g. ``itsm_engineering``) maps to a
        # known orchestrator agent, override every step's primaryAgent
        # so the single-shot LLM matcher cannot drift to a generic agent.
        # Step-level overrides (keyed by SubPhase) take precedence over
        # the blanket pin — e.g. the RCA step routes to a different agent.
        pinned_primary_id = (
            self._get_pinned_agent_map().get(active_skill) if active_skill else None
        )
        pinned_primary_id = _explicit_primary_agent_id(matching_flags) or pinned_primary_id
        pinned_overrides = (
            self._get_pinned_agent_overrides_map().get(active_skill, {})
            if active_skill
            else {}
        )
        if pinned_primary_id:
            logger.info(
                "[WorkflowMatcher] active_skill='%s' → pinning primaryAgent to '%s' for all %d steps",
                active_skill,
                pinned_primary_id,
                len(result.matches),
            )
            if pinned_overrides:
                logger.info(
                    "[WorkflowMatcher] Step-level overrides: %s",
                    pinned_overrides,
                )

        def primary_agent_id_for(match) -> Optional[str]:
            # Check step-level overrides first (keyed by SubPhase name)
            if pinned_overrides and match.step.sub_phase:
                override_id = pinned_overrides.get(match.step.sub_phase)
                if override_id:
                    logger.info(
                        "[WorkflowMatcher] Step %s SubPhase='%s' → override to '%s'",
                        match.step.step_number,
                        match.step.sub_phase,
                        override_id,
                    )
                    return override_id
            if pinned_primary_id:
                return pinned_primary_id
            return match.agent.agent_id if match.agent else None

        return {
            "strategy": "single-shot-llm-matching",
            "model": matcher.model_name,
            "matches": [
                {
                    "phase": match.step.phase,
                    "phase_description": match.step.phase_description or "",
                    "sub_phase": match.step.sub_phase,
                    "sub_phase_description": match.step.sub_phase_description or "",
                    "stepNumber": match.step.step_number,
                    "step_name": match.step.name,
                    "step_description": match.step.description,
                    "skills": match.skills,
                    "justification": match.justification,
                    "dependsOn": [],  # Sequential ordering handled by execution service
                    "isParallelizable": match.step.is_parallelizable,
                    # Slim payload: only carry agentId; full details hydrated from
                    # registry at execution time or via GET /v1/agents/{agent_id}
                    "primaryAgent": {"agentId": primary_agent_id_for(match)},
                    "primaryScore": (
                        match.agent_match.match_score if match.agent_match else None
                    ),
                    "secondaryAgents": get_secondary_agents(match),
                }
                for match in result.matches
            ],
        }

    async def _get_serialised_matches_hybrid(
        self,
        workflow_payload: Sequence[Dict[str, Any]],
        *,
        tenant_id: str,
        model_name: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Return serialisable matches using hybrid LLM + A2A matching.

        This combines:
        - LLM for skill inference (natural language understanding)
        - A2A for capability-based agent scoring (deterministic matching)

        Activated when AGENT_MATCHING_STRATEGY=hybrid.
        """
        steps = [WorkflowStep.from_dict(step) for step in workflow_payload]
        matcher = self._get_hybrid_matcher(model_name)

        result: HybridAgentMatcherResult = await matcher.plan(
            tenant_id=tenant_id,
            steps=steps,
        )

        return {
            "strategy": "hybrid-llm-a2a-matching",
            "model": matcher.model_name,
            "matches": [
                {
                    "phase": match.step.phase,
                    "phase_description": match.step.phase_description or "",
                    "sub_phase": match.step.sub_phase,
                    "sub_phase_description": match.step.sub_phase_description or "",
                    "stepNumber": match.step.step_number,
                    "step_name": match.step.name,
                    "step_description": match.step.description,
                    "inferredSkills": match.skills,
                    "justification": match.justification,
                    # Slim payload: only carry agentId; full details hydrated from
                    # registry at execution time or via GET /v1/agents/{agent_id}
                    "agentMetadata": {
                        "agentId": match.agent.agent_id if match.agent else None
                    },
                }
                for match in result.matches
            ],
        }


__all__ = ["WorkflowMatchingService"]
