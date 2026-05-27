"""
Plan Normalizer
Transforms agent-matching payload into a normalized execution plan
"""

import logging
import re
from typing import Any

from .models import NormalizedPlan, NormalizedStep

logger = logging.getLogger(__name__)


def _coerce_depends_on(value: Any) -> list[str]:
    """Coerce a dependsOn / Pre-Requisite value into ``list[str]``.

    Handles:
    - ``None`` / empty          → ``[]``
    - ``list``                  → pass-through
    - ``str`` (comma-separated) → split into list
    """
    if not value:
        return []
    if isinstance(value, list):
        return value
    if isinstance(value, str):
        return [s.strip() for s in value.split(",") if s.strip()]
    return []


class PlanNormalizer:
    """
    Normalizes agent-matching payload into executable plan.

    Input: Agent matching result with matches[] and unassigned[]
    Output: NormalizedPlan with ordered steps ready for execution

    Agent-matching service is responsible for assigning agents to all steps,
    so every step in the payload will include agent metadata.
    """

    def __init__(self):
        """
        Initialize the normalizer.
        """

    def normalize(self, payload: dict[str, Any]) -> NormalizedPlan:
        """
        Normalize a journey payload into a NormalizedPlan.

        Accepts two input shapes:

        1. Phases format (stored by execution service / JB API):
           {
               "phases": [
                   {
                       "stepNumber": "Step: 1",
                       "step_name": "...",
                       "step_description": "...",
                       "phase": "Phase 1: ...",
                       "primaryAgent": {"agentId": "..."},
                       "dependsOn": [],
                       "isParallelizable": false,
                       ...
                   }
               ]
           }

        2. Matches format (agent-matching service output):
           {
               "strategy": "llm-powered-matching",
               "model": "gpt-5-mini",
               "matches": [{"stepNumber": "Step: 1", ...}],
               "unassigned": []
           }

        Returns:
            NormalizedPlan with ordered steps

        Raises:
            ValueError: If payload is invalid or missing required fields
        """
        if not payload:
            raise ValueError("Payload cannot be empty")

        # ── Capture journey-level metadata up-front ──────────────────────────
        # The stored payload may carry a top-level ``metadata`` dict (e.g.
        # ITSM repo coordinates from PROJECT_CONTEXT).  We must preserve it
        # across the legacy-wrapper-unwrap and phases→matches transforms
        # below so it lands on the resulting ``NormalizedPlan.metadata``.
        _journey_metadata: dict[str, Any] = (
            payload.get("metadata") or {}
        ) if isinstance(payload, dict) else {}

        # ── Unwrap legacy {"matching_payload": {...}} wrapper ─────────────────
        # Old temporal_client._normalize_journey_payload() wrapped matches-format
        # payloads as {"matching_payload": {...}} before our standardization.
        # Unwrap it so the rest of the logic sees the inner dict directly.
        if (
            "matching_payload" in payload
            and "phases" not in payload
            and "matches" not in payload
        ):
            logger.info(
                "[NORMALIZER] Detected legacy matching_payload wrapper — unwrapping"
            )
            payload = payload["matching_payload"]
            # Inner payload may also carry metadata — prefer outer (already
            # captured) but fall back to inner so legacy callers still work.
            if not _journey_metadata:
                _journey_metadata = (
                    payload.get("metadata") or {}
                ) if isinstance(payload, dict) else {}

        # ── Detect and convert phases format ──────────────────────────────────
        if "phases" in payload and "matches" not in payload:
            logger.info(
                f"[NORMALIZER] Detected phases format — converting {len(payload['phases'])} phases to matches"
            )
            payload = self._phases_to_matches(payload)

        matching_payload = payload
        matches = matching_payload.get("matches", [])
        unassigned = matching_payload.get("unassigned", [])

        logger.info(
            f"Normalizing plan: {len(matches)} matched steps, "
            f"{len(unassigned)} unassigned"
        )

        # TODO - Market Research UMP - Demo (Not product due to scripted flow)
        # Debug log to trace toolMetadata presence through normalization
        for i, m in enumerate(matches):
            tool_meta = m.get("toolMetadata")
            if tool_meta:
                logger.info(
                    f"[NORMALIZER-DEBUG] Match {i} ({m.get('stepNumber')}) has toolMetadata: {tool_meta.get('tool_name')}"
                )

        # Process matched steps
        steps: list[NormalizedStep] = []
        step_ids_seen = set()

        for match in matches:
            step = self._normalize_matched_step(match)

            # Check for duplicate step IDs
            if step.step_id in step_ids_seen:
                logger.warning(f"Duplicate step ID found: {step.step_id}, skipping")
                continue

            step_ids_seen.add(step.step_id)
            steps.append(step)

        # Process unassigned steps
        for unassigned_step in unassigned:
            step = self._normalize_unassigned_step(unassigned_step)

            if step.step_id in step_ids_seen:
                logger.warning(f"Duplicate step ID found: {step.step_id}, skipping")
                continue

            step_ids_seen.add(step.step_id)
            steps.append(step)

        # Sort steps by step number
        steps.sort(key=lambda s: self._extract_step_number(s.step_number))

        # Remap depends_on: the LLM matching service emits sanitized IDs (e.g. "step-1")
        # but step_id is the raw stepNumber (e.g. "Step: 1"). Build a reverse lookup so
        # dependency edges resolve correctly in the DAG.
        sanitized_to_step_id = {
            self._sanitize_step_id(s.step_id): s.step_id for s in steps
        }
        for s in steps:
            remapped = []
            for dep in s.depends_on:
                if dep in sanitized_to_step_id:
                    remapped.append(sanitized_to_step_id[dep])
                else:
                    remapped.append(
                        dep
                    )  # already in raw format or unknown — pass through
            s.depends_on = remapped

        logger.info(f"Normalized {len(steps)} steps total")

        # Merge journey-level metadata captured from the stored payload
        # alongside our internal counters.  Stored values win on key
        # conflict so callers can override defaults if they ever need to.
        _plan_metadata: dict[str, Any] = {
            "original_matches": len(matches),
            "original_unassigned": len(unassigned),
        }
        if _journey_metadata:
            _plan_metadata.update(_journey_metadata)
            logger.info(
                "[NORMALIZER] Carried journey-level metadata onto NormalizedPlan: keys=%s",
                list(_journey_metadata.keys()),
            )

        return NormalizedPlan(
            steps=steps,
            metadata=_plan_metadata,
        )

    def _normalize_matched_step(self, match: dict[str, Any]) -> NormalizedStep:
        """
        Normalize a single matched step.

        Args:
            match: Matched step from payload

        Returns:
            NormalizedStep
        """
        step_number = match.get("stepNumber", "")
        step_name = match.get("step_name", "Unnamed Step")

        # Slim payload format: primaryAgent / agentMetadata carries only {"agentId": "..."}
        # Full agent details are hydrated from the registry at execution time.
        # Support both field names for backward compatibility.
        agent_meta = match.get("agentMetadata") or match.get("primaryAgent") or {}

        # TODO - Market Research UMP - Demo (Not product due to scripted flow)
        # Extract toolMetadata for MCP tool execution (market-research demo)
        tool_meta = match.get("toolMetadata")
        execution_mode = "mcp" if tool_meta else "agent"
        mcp_tool_name = tool_meta.get("tool_name") if tool_meta else None
        tool_chain = (
            tool_meta.get("tool_chain", [mcp_tool_name] if mcp_tool_name else [])
            if tool_meta
            else []
        )

        if tool_meta:
            logger.info(
                f"[NORMALIZER] Step {step_number} has toolMetadata: "
                f"tool_name={mcp_tool_name}, tool_chain={tool_chain}, execution_mode={execution_mode}"
            )

        return NormalizedStep(
            step_id=step_number,  # Use raw step_number directly as step_id
            step_number=step_number,
            name=step_name,
            description=match.get(
                "step_description"
            ),  # handle both camelCase and snake_case
            matched_agent_id=agent_meta.get("agentId"),
            matched_agent_name=agent_meta.get("agentName"),
            matched_agent_provider=agent_meta.get("provider"),
            justification=match.get("justification"),
            phase=match.get("phase"),
            phase_description=match.get("phase_description") or match.get("PhaseDescription"),
            sub_phase=match.get("sub_phase") or match.get("SubPhase"),
            sub_phase_description=match.get("sub_phase_description") or match.get("SubPhaseDescription"),
            depends_on=_coerce_depends_on(
                match.get("dependsOn") or match.get("Pre-Requisite")
            ),
            is_parallelizable=match.get("isParallelizable", True),
            agent_metadata=agent_meta,  # Store full metadata for direct resolution
            # TODO - Market Research UMP - Demo (Not product due to scripted flow)
            tool_metadata=tool_meta or {},  # Ensure dict, not None
            execution_mode=execution_mode,
            mcp_tool_name=mcp_tool_name,
            tool_chain=tool_chain,
        )

    def _normalize_unassigned_step(self, unassigned: dict[str, Any]) -> NormalizedStep:
        """
        Normalize an unassigned step.

        Agent-matching service is responsible for assigning fallback agents,
        so unassigned steps will include agentMetadata from the matching service.

        Args:
            unassigned: Unassigned step from payload (with agent metadata provided by matching service)

        Returns:
            NormalizedStep with agent metadata from matching payload
        """
        step_number = unassigned.get("stepNumber", "")
        step_name = unassigned.get("step_name", "Unnamed Step")

        # Slim payload format: primaryAgent / agentMetadata carries only {"agentId": "..."}
        # Full agent details are hydrated from the registry at execution time.
        # Support both field names for backward compatibility.
        agent_meta = (
            unassigned.get("agentMetadata") or unassigned.get("primaryAgent") or {}
        )

        # TODO - Market Research UMP - Demo (Not product due to scripted flow)
        # Extract toolMetadata for MCP tool execution (market-research demo)
        tool_meta = unassigned.get("toolMetadata")
        execution_mode = "mcp" if tool_meta else "agent"
        mcp_tool_name = tool_meta.get("tool_name") if tool_meta else None
        tool_chain = (
            tool_meta.get("tool_chain", [mcp_tool_name] if mcp_tool_name else [])
            if tool_meta
            else []
        )

        logger.info(
            f"Normalizing unassigned step '{step_name}' with agent: "
            f"{agent_meta.get('agentName', 'Unknown')}"
        )

        return NormalizedStep(
            step_id=step_number,  # Use raw step_number directly as step_id
            step_number=step_number,
            name=step_name,
            description=unassigned.get("description"),
            matched_agent_id=agent_meta.get("agentId"),
            matched_agent_name=agent_meta.get("agentName"),
            matched_agent_provider=agent_meta.get("provider"),
            justification=unassigned.get(
                "justification", "Agent assigned by matching service"
            ),
            phase=unassigned.get("phase"),
            phase_description=unassigned.get("phase_description") or unassigned.get("PhaseDescription"),
            sub_phase=unassigned.get("sub_phase") or unassigned.get("SubPhase"),
            sub_phase_description=unassigned.get("sub_phase_description") or unassigned.get("SubPhaseDescription"),
            depends_on=_coerce_depends_on(
                unassigned.get("dependsOn") or unassigned.get("Pre-Requisite")
            ),
            is_parallelizable=unassigned.get("isParallelizable", True),
            agent_metadata=agent_meta,  # Extract agent metadata from matching payload
            # TODO - Market Research UMP - Demo (Not product due to scripted flow)
            tool_metadata=tool_meta or {},  # Ensure dict, not None
            execution_mode=execution_mode,
            mcp_tool_name=mcp_tool_name,
            tool_chain=tool_chain,
        )

    def _phases_to_matches(self, payload: dict[str, Any]) -> dict[str, Any]:
        """
        Convert phases format into the matches format consumed by the rest of normalize().

        Input:  {"phases": [{"stepNumber": ..., "step_name": ..., "primaryAgent": {...}, ...}]}
        Output: {"matches": [...], "unassigned": []}
        """
        matches = []
        for step in payload.get("phases", []):
            primary_agent = step.get("primaryAgent") or {}
            agent_meta = {
                "agentId": (
                    primary_agent.get("agentId")
                    if isinstance(primary_agent, dict)
                    else None
                ),
                "agentName": (
                    primary_agent.get("agentName")
                    if isinstance(primary_agent, dict)
                    else None
                ),
                "provider": (
                    primary_agent.get("provider")
                    if isinstance(primary_agent, dict)
                    else None
                ),
            }
            matches.append(
                {
                    "stepNumber": step.get("stepNumber", step.get("step_number", "")),
                    "step_name": step.get("step_name", "Unnamed Step"),
                    "step_description": step.get("step_description", ""),
                    "agentMetadata": agent_meta,
                    "primaryAgent": primary_agent,
                    "justification": step.get("justification", ""),
                    "phase": step.get("phase", ""),
                    "phase_description": step.get("phase_description") or step.get("PhaseDescription", ""),
                    "sub_phase": step.get("sub_phase") or step.get("SubPhase", ""),
                    "sub_phase_description": step.get("sub_phase_description") or step.get("SubPhaseDescription", ""),
                    "dependsOn": _coerce_depends_on(
                        step.get("dependsOn") or step.get("Pre-Requisite")
                    ),
                    "isParallelizable": step.get("isParallelizable", False),
                    "primaryScore": step.get("primaryScore", 0),
                    "secondaryAgents": step.get("secondaryAgents", []),
                    "skills": step.get("skills", []),
                    "toolMetadata": step.get("toolMetadata") or {},
                }
            )
        return {"matches": matches, "unassigned": []}

    def _sanitize_step_id(self, step_number: str) -> str:
        """
        Sanitize step number into a valid step ID.

        Examples:
            "Step: 1" -> "step-1"
            "Step: 12" -> "step-12"
            "1" -> "step-1"

        Args:
            step_number: Original step number string

        Returns:
            Sanitized step ID
        """
        # Extract numeric part
        match = re.search(r"(\d+)", step_number)
        if match:
            num = match.group(1)
            return f"step-{num}"

        # Fallback: use hash of the step number
        import hashlib

        hash_val = hashlib.md5(step_number.encode()).hexdigest()[:8]
        return f"step-{hash_val}"

    def _extract_step_number(self, step_number: str) -> int:
        """
        Extract numeric step number for sorting.

        Args:
            step_number: Step number string (e.g., "Step: 1")

        Returns:
            Numeric step number
        """
        match = re.search(r"(\d+)", step_number)
        if match:
            return int(match.group(1))
        return 0
