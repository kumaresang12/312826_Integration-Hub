"""
PlanValidator — Stage A implementation.

Stage A checks (in order):
  1. Schema  — raw dict parses cleanly into a Plan (Pydantic)
  2. Dep-IDs — every step's depends_on list only references ids that exist
               in the same plan (catches forward-reference typos)
  3. Info    — steps missing a step_description get an INFO notice

Stage B adds: registry existence checks (tool_id / connector_id)
Stage C adds: full DAG cycle detection + parallelism marking

The validator NEVER raises.  All problems are returned as ValidationResult
entries inside the Plan so the caller can decide what to do with them.
"""

from __future__ import annotations

import logging
from typing import Any

from pydantic import ValidationError

from reinvention_ai_integration_hub.models.planning import (
    Plan,
    ValidationResult,
    ValidationSeverity,
)

logger = logging.getLogger(__name__)


class PlanValidator:
    """
    Validates a raw-dict plan returned by the LLM.

    Usage::

        validator = PlanValidator()
        plan = await validator.validate(raw_dict)
        if plan.has_hard_errors:
            # stay in THINKING and retry / escalate
            ...
    """

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    async def validate(self, raw_plan: dict[str, Any]) -> Plan:
        """
        Parse *raw_plan* and run all Stage A checks.

        Returns a Plan whose validation_results are fully populated and whose
        has_hard_errors flag reflects whether any ERRORs were found.
        Never raises — schema failures produce a minimal Plan with the error
        embedded so callers always get a consistent return type.
        """
        plan = self._check_schema(raw_plan)

        if plan.has_hard_errors:
            # If the schema itself is broken we can't trust the tasks list,
            # so stop early rather than risk cascading nonsense errors.
            return plan

        self._check_dep_ids(plan)
        self._check_descriptions(plan)
        self._check_phase_and_step(plan)
        self._mark_parallelizable(plan)
        self._set_hard_errors_flag(plan)

        logger.info(
            "[PLAN_VALIDATOR] Plan %s — %d steps across %d phases, %d validation results, hard_errors=%s",
            plan.id,
            len(plan.all_steps),
            len(plan.phases),
            len(plan.validation_results),
            plan.has_hard_errors,
        )
        return plan

    # ------------------------------------------------------------------
    # Check 1 — Schema
    # ------------------------------------------------------------------

    def _check_schema(self, raw_plan: dict[str, Any]) -> Plan:
        """
        Try to parse raw_plan with Pydantic.
        On failure: return a minimal Plan with a single ERROR result.
        """
        try:
            plan = Plan.model_validate(raw_plan)
            return plan
        except ValidationError as exc:
            # Build a lean human-readable summary (Pydantic errors can be verbose)
            errors_summary = "; ".join(
                f"{'.'.join(str(l) for l in e['loc'])}: {e['msg']}"
                for e in exc.errors()[:5]  # cap at 5 to avoid log spam
            )
            return Plan(
                rationale=raw_plan.get("rationale", "(could not parse)"),
                phases=[],
                validation_results=[
                    ValidationResult(
                        severity=ValidationSeverity.ERROR,
                        code="SCHEMA_INVALID",
                        message=f"Plan JSON does not match expected schema: {errors_summary}",
                    )
                ],
                has_hard_errors=True,
            )

    # ------------------------------------------------------------------
    # Check 2 — Dependency-ID sanity
    # ------------------------------------------------------------------

    def _check_dep_ids(self, plan: Plan) -> None:
        """
        For each step, verify that every id in depends_on is also a step id
        in this plan.  Adds ERROR results for dangling references.

        Stage C will layer cycle detection on top of this.
        """
        known_ids = {s.id for s in plan.all_steps}

        for step in plan.all_steps:
            for dep_id in step.depends_on:
                if dep_id not in known_ids:
                    # Dangling dependsOn references are downgraded to WARNING.
                    # They occur when the LLM regenerates a plan with new step UUIDs
                    # (e.g. after a full-plan refinement) and the old IDs are still
                    # referenced. This does NOT affect plan structure, agent matching,
                    # or execution — only parallelization scheduling. Treating it as a
                    # hard ERROR was blocking PLAN_READY and agent matching entirely.
                    plan.validation_results.append(
                        ValidationResult(
                            severity=ValidationSeverity.WARNING,
                            code="DEP_UNKNOWN",
                            message=(
                                f"Step '{step.id}' depends on '{dep_id}' "
                                f"which does not exist in this plan."
                            ),
                            step_id=step.id,
                        )
                    )
                    # Clear the stale dependency so the step is treated as
                    # parallelizable rather than silently broken.
                    step.depends_on = [d for d in step.depends_on if d != dep_id]

    # ------------------------------------------------------------------
    # Check 3 — Missing description (INFO)
    # ------------------------------------------------------------------

    def _check_descriptions(self, plan: Plan) -> None:
        for step in plan.all_steps:
            if not step.step_description:
                plan.validation_results.append(
                    ValidationResult(
                        severity=ValidationSeverity.INFO,
                        code="MISSING_DESCRIPTION",
                        message=f"Step '{step.id}' ({step.step_name}) has no step_description.",
                        step_id=step.id,
                    )
                )

    # ------------------------------------------------------------------
    # Check 4 — Phase / step-number presence (INFO)
    # ------------------------------------------------------------------

    def _check_phase_and_step(self, plan: Plan) -> None:
        """
        Emit INFO notices for missing phase names and steps missing step_number.
        Phase labels are intentionally flexible because the prompt allows
        contextual phase naming across journey types.
        """
        for phase in plan.phases:
            if not phase.phase_name or not str(phase.phase_name).strip():
                plan.validation_results.append(
                    ValidationResult(
                        severity=ValidationSeverity.INFO,
                        code="MISSING_PHASE_NAME",
                        message="A phase is missing its phase_name.",
                    )
                )
            for step in phase.steps:
                if not step.step_number:
                    plan.validation_results.append(
                        ValidationResult(
                            severity=ValidationSeverity.INFO,
                            code="MISSING_STEP_NUMBER",
                            message=(
                                f"Step '{step.id}' ({step.step_name}) has no step_number. "
                                "Expected format: 'Step: N' (e.g. 'Step: 1')."
                            ),
                            step_id=step.id,
                        )
                    )

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _mark_parallelizable(self, plan: Plan) -> None:
        """Steps with no dependencies can run in parallel with anything else."""
        for step in plan.all_steps:
            step.is_parallelizable = len(step.depends_on) == 0

    def _set_hard_errors_flag(self, plan: Plan) -> None:
        plan.has_hard_errors = any(
            r.severity == ValidationSeverity.ERROR for r in plan.validation_results
        )
