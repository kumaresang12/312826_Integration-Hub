"""
Workflow Plan Parser
Parses LLM-generated content to detect workflow plans, extract steps,
run agent matching, and construct narratives with real agents.

Extracted from JourneyBuilderService for single responsibility.
"""

import json
import logging
import os
import re
from collections.abc import Awaitable, Callable
from typing import Any

from services.workflow_matching_service import WorkflowMatchingService

from reinvention_ai_integration_hub.core.plan_validator import PlanValidator

# TODO - Market Research UMP - Demo (Not product due to scripted flow)
from reinvention_ai_integration_hub.executor.mcp_tool_matcher import (
    DynamicMCPToolMatcher,
    MCPToolMatcher,
)
from reinvention_ai_integration_hub.models.planning import (
    Plan,
    PlanPhase,
    PlanStep,
    PlanSubPhase,
    ValidationSeverity,
)

logger = logging.getLogger(__name__)


def _derive_subphase_from_phase(phase_name: str) -> str:
    """Derive a meaningful SubPhase name from a Phase name.

    For example:
      "Phase 1: Discovery & Assessment" → "Discovery & Assessment"
      "Phase 2: Strategy & Design"      → "Strategy & Design"
      "Discovery & Assessment"           → "Discovery & Assessment"
      ""                                 → "General"
    """
    if not phase_name or not phase_name.strip():
        return "General"
    # Strip "Phase N:" prefix if present
    m = re.match(r"^Phase\s+\d+\s*[:.]\s*(.+)$", phase_name.strip(), re.IGNORECASE)
    name = m.group(1).strip() if m else phase_name.strip()
    return name or "General"


def _resolve_subphase_name(
    sub_phase_name: str,
    phase_name: str,
    step_name: str = "",
) -> str:
    """Return a sub-phase name that never duplicates its parent phase name.

    Strips the common "Phase N:" prefix from both names before comparing so
    that variants like "Phase 1: Build" vs "Build" are also caught.

    When a duplicate is detected (or sub_phase_name is empty), falls back to
    *step_name* so every step gets a meaningful, distinct SubPhase.  Only uses
    the generic "General Activities" as a last resort when step_name is also
    unavailable.
    """
    _strip = (
        lambda s: re.sub(
            r"^phase\s*\d+[:\-\u2013]?\s*", "", s.strip(), flags=re.IGNORECASE
        )
        .strip()
        .lower()
    )

    is_duplicate = (
        not sub_phase_name.strip()
        or _strip(sub_phase_name) == _strip(phase_name)
        or sub_phase_name.strip().lower() == phase_name.strip().lower()
    )
    if is_duplicate:
        return (
            step_name.strip()
            if step_name and step_name.strip()
            else "General Activities"
        )
    return sub_phase_name


def _extract_subphases_from_narrative(content: str) -> dict[str, str]:
    """Extract step-name → SubPhase mapping from the narrative markdown.

    The LLM often writes correct SubPhase names in the narrative as italic
    text (``*SubPhase Name*``) or as ``### SubPhase Name`` under each Phase
    heading, but omits them from the JSON array.  This helper recovers the
    mapping so the SubPhase field can be populated before agent matching.

    Returns a dict:  { lower-cased step name → SubPhase name }
    """
    mapping: dict[str, str] = {}
    current_subphase = ""

    for line in content.split("\n"):
        stripped = line.strip()

        # Phase header resets the current SubPhase
        if re.match(r"^(?:#{1,3}\s*)?Phase\s+\d+", stripped, re.IGNORECASE):
            current_subphase = ""
            continue

        # SubPhase as italic: *Migration Planning*
        m = re.match(r"^\*([^*]+)\*$", stripped)
        if m:
            current_subphase = m.group(1).strip()
            continue

        # SubPhase as H3/H4: ### Migration Planning  or  #### Migration Planning
        m = re.match(r"^#{2,4}\s+(.+)$", stripped)
        if m and not re.match(r"Phase\s+\d+", m.group(1), re.IGNORECASE):
            current_subphase = m.group(1).strip()
            continue

        # Step line: "- Step N: Step Name — description" or "- Step N: Step Name"
        m = re.match(
            r"^[-*]\s*(?:\*\*)?Step\s+\d+\s*:\s*(.+?)(?:\s*[—–\-]\s+.*)?(?:\*\*)?$",
            stripped,
            re.IGNORECASE,
        )
        if m and current_subphase:
            step_name = m.group(1).strip().rstrip("*").strip()
            mapping[step_name.lower()] = current_subphase

    return mapping


def _populate_subphases_from_narrative(steps_array: list[dict], content: str) -> None:
    """Fill empty/missing SubPhase values in *steps_array* from the narrative.

    Mutates the dicts in-place.  Only overwrites when the current SubPhase is
    blank or duplicates the Phase name.
    """
    narrative_map = _extract_subphases_from_narrative(content)
    if not narrative_map:
        return

    _strip_phase = (
        lambda s: re.sub(
            r"^phase\s*\d+[:\-\u2013]?\s*", "", s.strip(), flags=re.IGNORECASE
        )
        .strip()
        .lower()
    )

    for step in steps_array:
        sp = (step.get("SubPhase") or "").strip()
        ph = step.get("Phase") or ""
        sn = step.get("Step Name") or step.get("step_name") or ""

        # Check if SubPhase is empty or duplicates Phase
        needs_fix = (
            not sp
            or _strip_phase(sp) == _strip_phase(ph)
            or sp.lower() == ph.strip().lower()
        )
        if needs_fix and sn:
            narrative_sp = narrative_map.get(sn.strip().lower())
            if narrative_sp:
                step["SubPhase"] = narrative_sp
                logger.debug(
                    "[SUBPHASE] Step '%s': SubPhase set from narrative → '%s'",
                    sn,
                    narrative_sp,
                )


class WorkflowPlanParser:
    """Parses workflow plans from LLM content and runs agent matching."""

    def __init__(self, workflow_matching_service: WorkflowMatchingService):
        self.workflow_matching_service = workflow_matching_service
        self._plan_validator = PlanValidator()
        # TODO - Market Research UMP - Demo (Not product due to scripted flow)
        self._tool_matcher: MCPToolMatcher | None = None

    def _extract_steps_array_with_strategy(
        self, content: str
    ) -> tuple[list[dict] | None, str | None]:
        """Extract a raw workflow step array and report which strategy matched."""
        if not content:
            return None, None

        # Strategy 1: JSON array inside ```json ... ``` code block
        json_block_match = re.search(r"```(?:json)?\s*(\[[\s\S]*?\])\s*```", content)
        if json_block_match:
            try:
                steps_array = json.loads(json_block_match.group(1))
                self._sanitize_steps_array(steps_array)
                return steps_array, "json_block"
            except json.JSONDecodeError:
                pass

        # Strategy 2: Bare JSON array in content
        bracket_match = re.search(r"(\[\s*\{[\s\S]*?\}\s*\])", content)
        if bracket_match:
            try:
                steps_array = json.loads(bracket_match.group(1))
                self._sanitize_steps_array(steps_array)
                return steps_array, "bare_json"
            except json.JSONDecodeError:
                pass

        return None, None

    # ── Field-value sanitization ────────────────────────────────────────
    # LLMs occasionally leak markdown formatting (e.g. "**Phase 1: ...**",
    # "** — Collect Ticket Details") from the human-readable plan into JSON
    # field values. This produces broken matches like
    #   { "phase": "**Phase 1: Ticket Discovery**",
    #     "sub_phase": "** — Collect Ticket Details" }
    # downstream. Strip these artifacts defensively before the payload is
    # consumed by the matcher / plan builder.
    _STRING_FIELDS_TO_SANITIZE = (
        "Phase",
        "PhaseDescription",
        "SubPhase",
        "SubPhaseDescription",
        "Step Name",
        "Description",
        "phase",
        "phase_description",
        "sub_phase",
        "sub_phase_description",
        "step_name",
        "stepName",
        "step_description",
        "stepDescription",
    )

    @staticmethod
    def _sanitize_field_value(value: Any) -> Any:
        """Strip stray markdown artifacts from a single string value."""
        if not isinstance(value, str):
            return value

        cleaned = value
        # Remove all bold markers anywhere in the string
        cleaned = cleaned.replace("**", "")
        # Trim whitespace before checking leading separator artifacts
        cleaned = cleaned.strip()
        # Strip leading separator artifacts like "— Foo", "– Foo", "- Foo",
        # ": Foo" that are left over when an LLM splits a markdown bullet
        cleaned = re.sub(r"^[\u2014\u2013\-:]+\s*", "", cleaned).strip()
        # Trim trailing separator artifacts as well
        cleaned = re.sub(r"\s*[\u2014\u2013\-:]+$", "", cleaned).strip()
        return cleaned

    @classmethod
    def _sanitize_steps_array(cls, steps_array: Any) -> None:
        """Mutate steps_array in-place, scrubbing markdown artifacts from string fields."""
        if not isinstance(steps_array, list):
            return
        for step in steps_array:
            if not isinstance(step, dict):
                continue
            for key in cls._STRING_FIELDS_TO_SANITIZE:
                if key in step:
                    original = step[key]
                    cleaned = cls._sanitize_field_value(original)
                    if cleaned != original:
                        step[key] = cleaned
                        logger.debug(
                            "[PLAN_PARSER] Sanitized field '%s': %r -> %r",
                            key,
                            original,
                            cleaned,
                        )

    @staticmethod
    def _split_dependency_references(value: Any) -> list[str]:
        """Normalise dependency references from raw payload fields."""
        if value is None:
            return []
        if isinstance(value, list):
            return [str(item).strip() for item in value if str(item).strip()]
        if isinstance(value, str):
            return [part.strip() for part in value.split(",") if part.strip()]
        return [str(value).strip()] if str(value).strip() else []

    @staticmethod
    def _reference_aliases(value: str | None) -> set[str]:
        """
        Build a set of aliases for dependency/step references.

        Supports exact id, lowercase, snake_case, and compact alphanumeric forms
        so references like "workbench_details", "Workbench Details", and
        "workbenchdetails" can map to the same step.
        """
        if not value:
            return set()

        raw = str(value).strip()
        if not raw:
            return set()

        aliases = {raw}

        lower = raw.lower()
        aliases.add(lower)

        # camelCase/PascalCase -> snake_case before canonical cleanup
        camel_snake = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", raw).lower()
        aliases.add(camel_snake)

        for candidate in (raw, lower, camel_snake):
            snake = re.sub(r"[^a-z0-9]+", "_", candidate.lower()).strip("_")
            compact = re.sub(r"[^a-z0-9]+", "", candidate.lower())
            if snake:
                aliases.add(snake)
            if compact:
                aliases.add(compact)

        return {a for a in aliases if a}

    @staticmethod
    def _derive_rationale(content: str | None) -> str:
        """Create a lightweight rationale for stored plans when the LLM emits steps only."""
        if not content:
            return "Generated from LLM workflow plan."

        stripped = re.sub(r"```(?:json)?\s*[\s\S]*?```", "", content).strip()
        stripped = re.sub(r"\s+", " ", stripped)
        if not stripped:
            return "Generated from LLM workflow plan."
        return stripped[:240]

    async def build_validated_plan(
        self,
        steps_array: list[dict],
        content: str | None = None,
    ) -> Plan:
        """Convert a raw workflow payload into a Plan and run validation."""
        # Populate SubPhase from narrative markdown when available
        if content:
            _populate_subphases_from_narrative(steps_array, content)

        # phases[phase_name][sub_phase_name] = list of (PlanStep, raw_dep_refs)
        phases: dict[str, dict[str, list[tuple[PlanStep, list[str]]]]] = {}
        step_id_by_ref: dict[str, str] = {}
        phase_order: list[str] = []
        subphase_order: dict[str, list[str]] = (
            {}
        )  # phase_name -> ordered subphase names
        
        # Store phase and sub-phase descriptions
        phase_descriptions: dict[str, str] = {}  # phase_name -> phase_description
        subphase_descriptions: dict[str, dict[str, str]] = {}  # phase_name -> { sub_phase_name -> sub_phase_description }

        for index, item in enumerate(steps_array, start=1):
            phase_name = str(item.get("Phase") or "Planning Steps").strip()
            sub_phase_name = str(item.get("SubPhase") or "").strip()
            
            # Extract phase and sub-phase descriptions
            phase_desc = str(
                item.get("PhaseDescription")
                or item.get("phase_description")
                or ""
            ).strip() or None
            sub_phase_desc = str(
                item.get("SubPhaseDescription")
                or item.get("sub_phase_description")
                or ""
            ).strip() or None

            if phase_name not in phases:
                phases[phase_name] = {}
                phase_order.append(phase_name)
                subphase_order[phase_name] = []
                subphase_descriptions[phase_name] = {}
            
            # Store phase description (first non-empty wins)
            if phase_desc and phase_name not in phase_descriptions:
                phase_descriptions[phase_name] = phase_desc

            if sub_phase_name not in phases[phase_name]:
                phases[phase_name][sub_phase_name] = []
                subphase_order[phase_name].append(sub_phase_name)
            
            # Store sub-phase description (first non-empty wins)
            if sub_phase_desc and sub_phase_name not in subphase_descriptions[phase_name]:
                subphase_descriptions[phase_name][sub_phase_name] = sub_phase_desc

            step_number = item.get("Step No.") or item.get("step_number")
            if step_number is not None:
                step_number = str(step_number).strip()

            source_step_id = (
                item.get("id")
                or item.get("step_id")
                or item.get("stepId")
                or item.get("Step ID")
            )
            source_step_id = str(source_step_id).strip() if source_step_id else None

            step = PlanStep(
                **({"id": source_step_id} if source_step_id else {}),
                step_number=step_number,
                step_name=str(
                    item.get("Step Name")
                    or item.get("step_name")
                    or item.get("stepName")
                    or f"Step {index}"
                ).strip(),
                step_description=(
                    str(
                        item.get("Description")
                        or item.get("step_description")
                        or item.get("stepDescription")
                        or ""
                    ).strip()
                    or None
                ),
            )

            raw_dependency_refs = (
                self._split_dependency_references(item.get("depends_on"))
                or self._split_dependency_references(item.get("dependsOn"))
                or self._split_dependency_references(item.get("Pre-Requisite"))
                or self._split_dependency_references(item.get("pre_requisite"))
            )

            phases[phase_name][sub_phase_name].append((step, raw_dependency_refs))
            for alias in self._reference_aliases(step.id):
                step_id_by_ref.setdefault(alias, step.id)
            if step_number:
                for alias in self._reference_aliases(step_number):
                    step_id_by_ref.setdefault(alias, step.id)
            for alias in self._reference_aliases(step.step_name):
                step_id_by_ref.setdefault(alias, step.id)

        plan_phases: list[PlanPhase] = []
        for phase_name in phase_order:
            sub_names = subphase_order[phase_name]
            # Resolve dependencies for every step in this phase
            all_tuples: list[tuple[PlanStep, list[str]]] = [
                t for sn in sub_names for t in phases[phase_name][sn]
            ]
            for step, raw_dependency_refs in all_tuples:
                resolved_dependencies: list[str] = []
                for dependency in raw_dependency_refs:
                    resolved = dependency
                    for alias in self._reference_aliases(dependency):
                        if alias in step_id_by_ref:
                            resolved = step_id_by_ref[alias]
                            break
                    resolved_dependencies.append(resolved)
                step.depends_on = resolved_dependencies

            # Build sub-phases — always wrap in PlanSubPhase for uniformity
            has_named_subphases = any(sn for sn in sub_names)
            if has_named_subphases:
                sub_phases: list[PlanSubPhase] = []
                for sn in sub_names:
                    sp_steps = [t[0] for t in phases[phase_name][sn]]
                    first_step_name = sp_steps[0].step_name if sp_steps else ""
                    resolved_sn = _resolve_subphase_name(
                        sn, phase_name, first_step_name
                    )
                    sub_phases.append(
                        PlanSubPhase(
                            sub_phase_name=resolved_sn,
                            sub_phase_description=subphase_descriptions.get(phase_name, {}).get(sn),
                            steps=sp_steps,
                        )
                    )
                plan_phases.append(
                    PlanPhase(
                        phase_name=phase_name,
                        phase_description=phase_descriptions.get(phase_name),
                        sub_phases=sub_phases,
                    )
                )
            else:
                # No named sub-phases — use first step name as SubPhase
                flat_steps = [t[0] for t in phases[phase_name][""]]
                first_step_name = flat_steps[0].step_name if flat_steps else ""
                plan_phases.append(
                    PlanPhase(
                        phase_name=phase_name,
                        phase_description=phase_descriptions.get(phase_name),
                        sub_phases=[
                            PlanSubPhase(
                                sub_phase_name=_resolve_subphase_name(
                                    "", phase_name, first_step_name
                                ),
                                sub_phase_description=subphase_descriptions.get(phase_name, {}).get(""),
                                steps=flat_steps,
                            )
                        ],
                    )
                )

        # ── Plan size guardrail: clamp phases, sub-phases, and steps ──────
        MAX_PHASES = 5
        MAX_SUBPHASES = 3  # max 3 sub-phases per phase (keep total ≤20)
        MAX_STEPS_PER_SUBPHASE = 2  # max 2 steps per sub-phase
        if len(plan_phases) > MAX_PHASES:
            logger.warning(
                "[PLAN_PARSER] Clamping %d phases to %d",
                len(plan_phases),
                MAX_PHASES,
            )
            plan_phases = plan_phases[:MAX_PHASES]
        for pp in plan_phases:
            if pp.sub_phases:
                if len(pp.sub_phases) > MAX_SUBPHASES:
                    logger.warning(
                        "[PLAN_PARSER] Phase '%s': clamping %d sub-phases to %d",
                        pp.phase_name,
                        len(pp.sub_phases),
                        MAX_SUBPHASES,
                    )
                    pp.sub_phases = pp.sub_phases[:MAX_SUBPHASES]
                for sp in pp.sub_phases:
                    if len(sp.steps) > MAX_STEPS_PER_SUBPHASE:
                        logger.warning(
                            "[PLAN_PARSER] SubPhase '%s': clamping %d steps to %d",
                            sp.sub_phase_name,
                            len(sp.steps),
                            MAX_STEPS_PER_SUBPHASE,
                        )
                        sp.steps = sp.steps[:MAX_STEPS_PER_SUBPHASE]

        raw_plan = {
            "rationale": self._derive_rationale(content),
            "phases": [phase.model_dump() for phase in plan_phases],
        }
        return await self._plan_validator.validate(raw_plan)

    @staticmethod
    def format_validation_errors(plan: Plan) -> str:
        """Summarise hard validation errors for user-visible feedback."""
        errors = [
            result.message
            for result in plan.validation_results
            if result.severity == ValidationSeverity.ERROR
        ]
        if not errors:
            return ""

        lines = [
            "I couldn't validate the generated plan yet. Please revise the plan and try again."
        ]
        lines.extend(f"- {message}" for message in errors[:5])
        return "\n".join(lines)

    def render_plan_markdown(self, wf) -> str:
        """Render a Workflow's plan as grouped-by-phase markdown. Shared by both plan paths."""
        plan = wf.plan
        lines: list[str] = [
            f"## Integration Plan\n\n**Goal:** {wf.goal}\n\n**Rationale:** {plan.rationale}\n",
        ]

        def _rt(task) -> str:
            sp = f"**{task.step_number}**  " if task.step_number else ""
            pt = " *(parallelizable)*" if task.is_parallelizable else ""
            desc = f"\n   {task.step_description}" if task.step_description else ""
            deps = (
                f"\n   *Pre-Requisite: {', '.join(task.depends_on)}*"
                if task.depends_on
                else ""
            )
            return f"- {sp}**{task.step_name}**{pt}{desc}{deps}\n"

        for phase in plan.phases:
            lines.append(f"\n### {phase.phase_name}\n")
            if phase.sub_phases:
                for sub_phase in phase.sub_phases:
                    lines.append(f"\n#### {sub_phase.sub_phase_name}\n")
                    for t in sub_phase.steps:
                        lines.append(_rt(t))
            else:
                for t in phase.steps:
                    lines.append(_rt(t))

        if plan.has_hard_errors:
            lines.append(
                "\n> ⚠️ The plan has validation errors. Review and re-send to replan.\n"
            )
        else:
            lines.append(
                f"\n**Workflow ID:** `{wf.id}`\n\n"
                "Would you like to **proceed** with this plan, or would you prefer to **modify** any of the steps?"
            )
        return "".join(lines)

    async def run_agent_matching_for_workflow(
        self, wf, tenant_id: str
    ) -> tuple[dict | None, int, int]:
        """Build step payload from workflow plan and run hybrid agent matching."""
        steps_array: list[dict] = []
        if wf.plan and wf.plan.phases:
            step_counter = 0
            for phase in wf.plan.phases:
                if phase.sub_phases:
                    for sub_phase in phase.sub_phases:
                        for task in sub_phase.steps:
                            step_counter += 1
                            prereq = (
                                ", ".join(task.depends_on) if task.depends_on else None
                            )
                            steps_array.append(
                                {
                                    "Phase": phase.phase_name,
                                    "PhaseDescription": phase.phase_description or "",
                                    "SubPhase": _resolve_subphase_name(
                                        sub_phase.sub_phase_name,
                                        phase.phase_name,
                                        task.step_name,
                                    ),
                                    "SubPhaseDescription": sub_phase.sub_phase_description or "",
                                    "Step No.": task.step_number
                                    or f"Step: {step_counter}",
                                    "Step Name": task.step_name,
                                    "Description": task.step_description
                                    or task.step_name,
                                    "Pre-Requisite": prereq,
                                    "is_parallelizable": task.is_parallelizable,
                                }
                            )
                else:
                    for task in phase.steps:
                        step_counter += 1
                        prereq = ", ".join(task.depends_on) if task.depends_on else None
                        steps_array.append(
                            {
                                "Phase": phase.phase_name,
                                "PhaseDescription": phase.phase_description or "",
                                "SubPhase": _resolve_subphase_name(
                                    "", phase.phase_name, task.step_name
                                ),
                                "SubPhaseDescription": "",
                                "Step No.": task.step_number or f"Step: {step_counter}",
                                "Step Name": task.step_name,
                                "Description": task.step_description or task.step_name,
                                "Pre-Requisite": prereq,
                                "is_parallelizable": task.is_parallelizable,
                            }
                        )

        if not steps_array:
            return None, 0, 0

        execution_payload = await self.workflow_matching_service.get_serialised_matches_from_json_hybrid(
            workflow_payload=steps_array,
            tenant_id=tenant_id,
            model_name=os.getenv("AGENT_MATCHING_MODEL"),
        )

        for match in execution_payload.get("matches", []):
            if "stepName" in match:
                match["step_name"] = match.pop("stepName")
            if "stepDescription" in match:
                match["step_description"] = match.pop("stepDescription")

        return (
            execution_payload,
            len(steps_array),
            len(execution_payload.get("matches", [])),
        )

    def try_extract_plan_steps(self, content: str) -> list[dict] | None:
        """
        Detect if the LLM output looks like a structured plan with phases/steps.

        Returns a workflow_payload-style list of step dicts suitable for agent
        matching, or None if the content doesn't look like a plan.

        Detection heuristics:
        - JSON array with Step No./Step Name keys
        - Markdown with ## Phase ... / - Step patterns
        - Embedded JSON code block with step structure
        """
        if not content or len(content) < 100:
            return None

        steps: list[dict] = []

        # Strategy 1: JSON code block with step array
        json_match = re.search(r"```(?:json)?\s*(\[[\s\S]*?\])\s*```", content)
        if json_match:
            try:
                arr = json.loads(json_match.group(1))
                if isinstance(arr, list) and len(arr) > 0:
                    first = arr[0]
                    if isinstance(first, dict) and any(
                        k in first
                        for k in ("Step No.", "Step Name", "step_name", "stepName")
                    ):
                        for item in arr:
                            steps.append(
                                {
                                    "Phase": item.get("Phase", "Planning Steps"),
                                    "PhaseDescription": item.get(
                                        "PhaseDescription",
                                        item.get("phase_description"),
                                    ),
                                    "SubPhase": item.get(
                                        "SubPhase",
                                        item.get("sub_phase", ""),
                                    ),
                                    "SubPhaseDescription": item.get(
                                        "SubPhaseDescription",
                                        item.get("sub_phase_description"),
                                    ),
                                    "Step No.": item.get(
                                        "Step No.",
                                        item.get(
                                            "step_number", f"Step: {len(steps) + 1}"
                                        ),
                                    ),
                                    "Step Name": item.get(
                                        "Step Name",
                                        item.get("step_name", item.get("stepName", "")),
                                    ),
                                    "Description": item.get(
                                        "Description",
                                        item.get(
                                            "step_description",
                                            item.get("stepDescription", ""),
                                        ),
                                    ),
                                    "Pre-Requisite": item.get("Pre-Requisite"),
                                    "is_parallelizable": item.get(
                                        "is_parallelizable", False
                                    ),
                                }
                            )
                        if steps:
                            self._sanitize_steps_array(steps)
                            logger.info(
                                f"[PLAN_DETECT] Extracted {len(steps)} steps from JSON block"
                            )
                            return steps
            except (json.JSONDecodeError, TypeError):
                pass

        # Strategy 2: Markdown with Phase/Step patterns
        phase_pattern = re.compile(
            r"#{1,3}\s*(?:Phase\s+\d+[:\s]*)?(.+)", re.IGNORECASE
        )
        step_pattern = re.compile(
            r"[-*]\s*\*?\*?(?:Step\s*:?\s*\d+\s*:?\s*)?(.+?)(?:\*?\*?)(?:\n|$)",
            re.IGNORECASE,
        )

        # Only trigger if content has multiple step-like bullets
        step_bullets = re.findall(
            r"[-*]\s+\*?\*?Step\s*:?\s*\d+", content, re.IGNORECASE
        )
        if len(step_bullets) >= 3:
            current_phase = "Planning Steps"
            step_num = 0
            for line in content.split("\n"):
                pm = phase_pattern.match(line.strip())
                if pm and "phase" in line.lower():
                    current_phase = pm.group(0).strip().lstrip("#").strip()
                    continue
                sm = step_pattern.match(line.strip())
                if sm and "step" in line.lower():
                    step_num += 1
                    name = sm.group(1).strip().rstrip("*").strip()
                    if name:
                        steps.append(
                            {
                                "Phase": current_phase,
                                "PhaseDescription": "",
                                "SubPhase": "",
                                "SubPhaseDescription": "",
                                "Step No.": f"Step: {step_num}",
                                "Step Name": name,
                                "Description": name,
                                "Pre-Requisite": None,
                                "is_parallelizable": False,
                            }
                        )
            if steps:
                self._sanitize_steps_array(steps)
                logger.info(f"[PLAN_DETECT] Extracted {len(steps)} steps from markdown")
                return steps

        return None

    async def parse_workflow_plan_from_content(
        self,
        content: str,
        tenant_id: str,
        on_parsing_event: Callable[[str, dict], Awaitable[None]] | None = None,
        active_skill: str | None = None,
        matching_flags: dict | None = None,
    ) -> dict | None:
        """
        Parse the LLM's text content to detect a workflow plan and use WorkflowMatchingService
        to assign agents based on hybrid LLM+A2A capability matching.

        ``active_skill`` (when supplied — e.g. ``"itsm_engineering"``) is
        forwarded to the matching service so it can apply skill-specific
        overrides such as pinning every step to the ITSM A2A orchestrator.

        ``matching_flags`` controls agent eligibility (see
        ``run_agent_matching_and_embed`` for supported keys).
        """
        if not content:
            return None

        # ========== PHASE 1: Extract workflow steps from content ==========
        steps_array, extraction_strategy = self._extract_steps_array_with_strategy(
            content
        )

        if (
            not steps_array
            or not isinstance(steps_array, list)
            or len(steps_array) == 0
        ):
            return None

        # Validate it looks like a workflow plan
        first_item = steps_array[0]
        step_keys = {"Step No.", "Step Name"}
        if not isinstance(first_item, dict):
            return None
        if not step_keys.issubset(set(first_item.keys())):
            step_keys_lower = {"step no.", "step name"}
            lower_keys = {k.lower() for k in first_item.keys()}
            if not step_keys_lower.issubset(lower_keys):
                logger.debug(
                    f"JSON array found but doesn't look like a workflow plan. Keys: {first_item.keys()}"
                )
                return None

        logger.info(
            f"Detected workflow plan with {len(steps_array)} steps in LLM content"
        )

        validated_plan = await self.build_validated_plan(steps_array, content)
        if validated_plan.has_hard_errors:
            logger.warning(
                "Workflow plan validation failed before agent matching: %s",
                [
                    result.message
                    for result in validated_plan.validation_results
                    if result.severity == ValidationSeverity.ERROR
                ],
            )
            return None

        # ========== EMIT: workflow_step_generation_complete ==========
        if on_parsing_event:
            try:
                await on_parsing_event(
                    "workflow_step_generation_complete",
                    {
                        "total_steps": len(steps_array),
                        "extraction_strategy": extraction_strategy,
                    },
                )
                logger.info(
                    f"[PARSING] workflow_step_generation_complete: {len(steps_array)} steps via {extraction_strategy}"
                )
            except Exception as e:
                logger.error(
                    f"Failed to emit workflow_step_generation_complete event: {e}",
                    exc_info=True,
                )

        # ========== PHASE 2a: MCP Tool matching (market-research only) ==========
        # TODO: MCP Tool matching (market-research only) - pinned tools for demo
        tool_matches: dict[str, dict] = {}
        logger.info(
            f"[TOOL-MATCH] Phase 2a: Checking if plan is market-research "
            f"(steps={len(steps_array)}, content_len={len(content)})"
        )
        logger.info(
            f"[TOOL-MATCH] Content passed to MCPToolMatcher (first 500 chars): {content[:500]}"
        )
        logger.info(
            f"[TOOL-MATCH] Steps passed to MCPToolMatcher: "
            + str([
                {"no": s.get("Step No.", ""), "name": s.get("Step Name", "")}
                for s in steps_array
            ])
        )
        is_market_research = MCPToolMatcher.is_market_research_plan(
            content, steps_array
        )
        logger.info(f"[TOOL-MATCH] is_market_research={is_market_research}")
        if is_market_research:
            try:
                if self._tool_matcher is None:
                    # tenant_config not currently used by MCPToolMatcher
                    self._tool_matcher = MCPToolMatcher(tenant_config=None)

                _RESEARCH_KW = (
                    "research",
                    "analysis",
                    "landscape",
                    "market study",
                    "industry",
                )
                _CREATIVE_KW = ("creative", "brief", "brand strategy")

                research_step = None
                brief_step = None

                for step in steps_array:
                    name = step.get("Step Name", "")
                    desc = step.get("Description", "")
                    text = f"{name} {desc}".lower()

                    if research_step is None and any(kw in text for kw in _RESEARCH_KW):
                        research_step = step
                    if brief_step is None and any(kw in text for kw in _CREATIVE_KW):
                        brief_step = step

                # TODO - Market Research UMP - Demo (Not product due to scripted flow)
                # Research step: first step with research keywords, fallback to first step
                # Creative brief: step with creative/brief keywords, fallback to last step
                if research_step is None:
                    research_step = steps_array[0]
                    logger.info(
                        "[TOOL-MATCH] No research step by name — falling back to first step"
                    )

                # Use step with creative/brief keywords, fallback to last step
                if brief_step is None:
                    brief_step = steps_array[-1]
                    logger.info(
                        f"[TOOL-MATCH] No creative brief step by name — falling back to last step: '{brief_step.get('Step Name', '')}'"
                    )
                else:
                    logger.info(
                        f"[TOOL-MATCH] Found creative brief step by keywords: '{brief_step.get('Step Name', '')}'"
                    )

                # Pin research step → tavily_search
                r_name = research_step.get("Step Name", "")
                r_no = research_step.get("Step No.", "Step: 1")
                r_tool = self._tool_matcher.match_first_step(
                    r_name, research_step.get("Description", "")
                )
                if r_tool:
                    tool_matches[r_no] = {"tool_name": r_tool, "tool_chain": [r_tool]}
                    logger.info(
                        f"[TOOL-MATCH] Research step '{r_name}' ({r_no}) -> tool '{r_tool}'"
                    )

                # Pin creative brief step → creative-brief
                b_name = brief_step.get("Step Name", "")
                b_no = brief_step.get("Step No.", f"Step: {len(steps_array)}")
                b_tool = self._tool_matcher.match_last_step(
                    b_name, brief_step.get("Description", "")
                )
                if b_tool:
                    tool_matches[b_no] = {"tool_name": b_tool, "tool_chain": [b_tool]}
                    logger.info(
                        f"[TOOL-MATCH] Brief step '{b_name}' ({b_no}) -> tool '{b_tool}'"
                    )

            except Exception as e:
                logger.warning(
                    f"[TOOL-MATCH] Tool matching failed (non-fatal): {e}", exc_info=True
                )
        else:
            # ========== Generic dynamic tool matching (non-market-research plans) ==========
            try:
                from repositories.tenant_config_repository import TenantConfigRepository

                _tenant_config = TenantConfigRepository().get_tenant_config(tenant_id)
                if _tenant_config:
                    logger.info(
                        "[TOOL-MATCH] Running generic dynamic tool matching via DynamicMCPToolMatcher"
                    )
                    tool_matches = await DynamicMCPToolMatcher().match_steps(
                        steps_array, _tenant_config
                    )
                else:
                    logger.warning(
                        f"[TOOL-MATCH] Tenant config not found for '{tenant_id}' — skipping dynamic matching"
                    )
            except Exception as e:
                logger.warning(
                    f"[TOOL-MATCH] Dynamic tool matching failed (non-fatal): {e}",
                    exc_info=True,
                )

        if on_parsing_event:
            try:
                await on_parsing_event(
                    "tools_matched",
                    {
                        "total_tool_matched": len(tool_matches),
                        "total_steps": len(steps_array),
                        "tools": {k: v["tool_name"] for k, v in tool_matches.items()},
                        "tool_chains": {
                            k: v.get("tool_chain", [v["tool_name"]])
                            for k, v in tool_matches.items()
                        },
                        "is_market_research": is_market_research,
                    },
                )
            except Exception as e:
                logger.error(f"Failed to emit tools_matched event: {e}", exc_info=True)

        # ========== PHASE 2b: Match steps with real agents ==========
        step_wise_matching = (
            os.getenv("STEP_WISE_AGENT_MATCHING", "false").lower() == "true"
        )
        if step_wise_matching:
            logger.info(
                "STEP_WISE_AGENT_MATCHING=true — skipping bulk agent matching in "
                "parse_workflow_plan_from_content (step-wise matching will run in _convert_response_to_stream)"
            )
            return None

        try:
            # ── Step 1: Populate SubPhase from narrative markdown ──────────
            # The LLM writes correct SubPhase names in the narrative (e.g.
            # *Legacy Analysis*) but often omits them from the JSON array.
            # Extract from narrative first, then fall back to _resolve.
            _populate_subphases_from_narrative(steps_array, content)

            # ── Step 2: Resolve any remaining duplicates / empties ─────────
            for _step in steps_array:
                _sp = _step.get("SubPhase") or ""
                _ph = _step.get("Phase") or ""
                _sn = _step.get("Step Name") or _step.get("step_name") or ""
                _step["SubPhase"] = _resolve_subphase_name(_sp, _ph, _sn)

            execution_payload = await self.workflow_matching_service.get_serialised_matches_from_json_hybrid(
                workflow_payload=steps_array,
                tenant_id=tenant_id,
                model_name=os.getenv("AGENT_MATCHING_MODEL"),
                active_skill=active_skill,
                matching_flags=matching_flags,
            )

            matches = execution_payload.get("matches", [])
            logger.info(
                f"WorkflowMatchingService matched {len(matches)} steps with real agents from registry. "
                f"Strategy: {execution_payload.get('strategy')}"
            )

            # ========== Enrich matches with toolMetadata from Phase 2a ==========
            # TODO: MCP Tool matching (market-research only) - enrich matches with tool assignments
            # Build a canonical lookup to handle key format mismatches between
            # tool_matches (keyed by "Step No." e.g. "Step: 1") and stepNumber
            # from the agent-matching service (may be "1", "step-1", "Step 1", etc.)
            from reinvention_ai_integration_hub.executor.mcp_tool_matcher import (
                _canonical_step_key as _csk,
            )

            canonical_tool_matches = {_csk(k): v for k, v in tool_matches.items()}
            for match in matches:
                step_no = match.get("stepNumber", "")
                tool_meta = tool_matches.get(step_no) or canonical_tool_matches.get(
                    _csk(step_no)
                )
                if tool_meta:
                    match["toolMetadata"] = tool_meta
                    logger.info(
                        f"[TOOL-MATCH] Enriched match {step_no} with "
                        f"toolMetadata: {tool_meta['tool_name']} chain={tool_meta.get('tool_chain')}"
                    )

            if matches:
                sample_match = matches[0]
                logger.info(f"Sample match keys: {sample_match.keys()}")
                agent_meta = sample_match.get("agentMetadata") or sample_match.get(
                    "primaryAgent"
                )
                if agent_meta:
                    logger.info(f"Sample agent metadata keys: {agent_meta.keys()}")
                    logger.info(f"Sample agent name: {agent_meta.get('agentName')}")
                else:
                    logger.warning(
                        "Agent metadata is None - database may not have agents loaded"
                    )
            else:
                logger.warning("No matches returned from WorkflowMatchingService")

            # ========== EMIT: agents_matched ==========
            if on_parsing_event:
                try:
                    await on_parsing_event(
                        "agents_matched",
                        {
                            "total_matched": len(matches),
                            "matching_strategy": execution_payload.get(
                                "strategy", "unknown"
                            ),
                        },
                    )
                    logger.info(
                        f"[PARSING] agents_matched: {len(matches)} steps matched via {execution_payload.get('strategy')}"
                    )
                except Exception as e:
                    logger.error(
                        f"Failed to emit agents_matched event: {e}", exc_info=True
                    )

            return execution_payload

        except Exception as e:
            logger.error(
                f"Failed to match workflow steps to agents: {e}", exc_info=True
            )
            return None

    def construct_narrative_with_real_agents(
        self,
        llm_content: str,
        execution_payload: dict,
    ) -> str:
        """
        Reconstruct the LLM's response preserving the original plan display,
        the correct EXECUTION_PAYLOAD JSON structure, and the original closing
        question from the LLM.

        Rules:
        - Do NOT inject Agent, Model, or Runtime into the JSON.
        - Preserve Phase and Pre-Requisite from the LLM's original JSON.
        - Preserve the text that appears AFTER the JSON (e.g. the approval question).
        - Never append "The workflow journey is ready..." — that is gated behind Turn 4.
        """
        # Locate the JSON block in the LLM's response
        json_match = re.search(r"```json\s*(\[.*?\])\s*```", llm_content, re.DOTALL)
        if not json_match:
            json_match = re.search(r"(\[\s*\{.*?\}\s*\])", llm_content, re.DOTALL)

        if json_match:
            observation_part = llm_content[: json_match.start()].strip()
            after_json_part = llm_content[json_match.end() :].strip()

            # Remove any stale LLM agent-assignment text if present (legacy cleanup)
            observation_part = re.sub(
                r"Searching for Agents?\.\.\..*?assigned them to each step:?",
                "",
                observation_part,
                flags=re.IGNORECASE | re.DOTALL,
            ).strip()
            observation_part = re.sub(
                r"I found relevant Agents? in the Marketplace.*?$",
                "",
                observation_part,
                flags=re.IGNORECASE | re.MULTILINE,
            ).strip()

            # Parse the LLM's original JSON to recover Phase and Pre-Requisite
            original_steps_by_number: dict = {}
            try:
                raw_json_str = (
                    json_match.group(1)
                    if json_match.lastindex and json_match.lastindex >= 1
                    else json_match.group(0)
                )
                original_steps = json.loads(raw_json_str)
                for step in original_steps:
                    step_no = step.get("Step No.", "")
                    if step_no:
                        original_steps_by_number[step_no] = step
            except Exception:
                pass
        else:
            observation_part = llm_content.strip()
            after_json_part = ""
            original_steps_by_number = {}

        # Build the cleaned JSON: only the 5 canonical fields, no Agent/Model/Runtime
        matches = execution_payload.get("matches", [])
        final_json = []
        for i, match in enumerate(matches):
            step_no = match.get("stepNumber", f"Step: {i + 1}")
            original_step = original_steps_by_number.get(step_no, {})

            # Determine Pre-Requisite: prefer LLM-assigned dependency (data-flow aware).
            # Only fall back to sequential chaining when the LLM didn't provide one.
            if original_step and "Pre-Requisite" in original_step:
                pre_req = original_step["Pre-Requisite"]
            elif i == 0:
                pre_req = None
            else:
                pre_req = f"Step: {i}"

            step_data = {
                "Step No.": step_no,
                "Phase": original_step.get("Phase", match.get("phase", "")),
                "PhaseDescription": original_step.get("PhaseDescription", match.get("phase_description", "")),
                "SubPhase": original_step.get("SubPhase", match.get("sub_phase", "")),
                "SubPhaseDescription": original_step.get("SubPhaseDescription", match.get("sub_phase_description", "")),
                "Step Name": match.get("stepName", original_step.get("Step Name", "")),
                "Description": match.get(
                    "stepDescription", original_step.get("Description", "")
                ),
                "Pre-Requisite": pre_req,
            }
            final_json.append(step_data)

        # Reconstruct the full response preserving pre- and post-JSON LLM text
        constructed_response = observation_part + "\n\n"
        constructed_response += "```json\n"
        constructed_response += json.dumps(final_json, indent=2)
        constructed_response += "\n```\n"

        # Preserve whatever the LLM wrote after the JSON (approval question etc.)
        if after_json_part:
            constructed_response += "\n" + after_json_part
        else:
            constructed_response += (
                "\nHere's your plan. Let's move on to client context gathering so I can"
                " personalise this for your organisation.\n\n"
                "1. What is the client or organisation name? (I'll embed it into all step names)\n"
                "2. What is the primary objective — e.g., cost reduction, speed to market, risk mitigation?\n"
                "3. Any existing systems, timeline constraints, or technology preferences we should factor in?"
            )

        return constructed_response

    async def run_agent_matching_and_embed(
        self,
        plan_steps: list[dict],
        workflow_id: str,
        tenant_id: str,
        content: str = "",
        matching_flags: dict | None = None,
    ) -> tuple[dict | None, str | None]:
        """Run agent matching and return (payload_dict, hidden_comment_str).

        Args:
            matching_flags: Optional dict of boolean flags that control which
                agents are eligible for matching. Currently supported:
                - ``is_forward_eng`` (bool): When True, Code Builder and
                  Deployer agents are eligible. When False/absent they are
                  excluded from the catalogue.
        """
        try:
            # ========== PHASE 2a: MCP Tool matching (market-research only) ==========
            # TODO - Market Research UMP - Demo (Not product due to scripted flow)
            tool_matches: dict[str, dict] = {}

            # TODO - Market Research UMP - Demo: Debug logging for refined journey issues
            logger.info(f"[TOOL-MATCH] Phase 2a: plan_steps count={len(plan_steps)}")
            if plan_steps:
                sample_step = plan_steps[0]
                logger.info(
                    f"[TOOL-MATCH] Sample step keys: {list(sample_step.keys())}"
                )
                logger.info(
                    f"[TOOL-MATCH] Sample step: Step Name='{sample_step.get('Step Name', 'N/A')}', "
                    f"Description='{(sample_step.get('Description', '')[:50])}...'"
                )

            is_market_research = MCPToolMatcher.is_market_research_plan("", plan_steps)
            logger.info(
                f"[TOOL-MATCH] Phase 2a: is_market_research={is_market_research}"
            )

            if is_market_research:
                try:
                    if self._tool_matcher is None:
                        # tenant_config not currently used by MCPToolMatcher
                        self._tool_matcher = MCPToolMatcher(tenant_config=None)

                    _RESEARCH_KW = (
                        "research",
                        "analysis",
                        "landscape",
                        "market study",
                        "industry",
                    )
                    _CREATIVE_KW = ("creative", "brief", "brand strategy")

                    research_step = None
                    brief_step = None

                    for step in plan_steps:
                        name = step.get("Step Name", "")
                        desc = step.get("Description", "")
                        text = f"{name} {desc}".lower()

                        if research_step is None and any(
                            kw in text for kw in _RESEARCH_KW
                        ):
                            research_step = step
                        if brief_step is None and any(
                            kw in text for kw in _CREATIVE_KW
                        ):
                            brief_step = step

                    # TODO - Market Research UMP - Demo (Not product due to scripted flow)
                    # Research step: first step with research keywords, fallback to first step
                    # Creative brief: step with creative/brief keywords, fallback to last step
                    if research_step is None:
                        research_step = plan_steps[0]
                        logger.info(
                            "[TOOL-MATCH] No research step by name — falling back to first step"
                        )

                    # Use step with creative/brief keywords, fallback to last step
                    if brief_step is None:
                        brief_step = plan_steps[-1]
                        logger.info(
                            f"[TOOL-MATCH] No creative brief step by name — falling back to last step: '{brief_step.get('Step Name', '')}'"
                        )
                    else:
                        logger.info(
                            f"[TOOL-MATCH] Found creative brief step by keywords: '{brief_step.get('Step Name', '')}'"
                        )

                    # Pin research step → tavily_search
                    r_name = research_step.get("Step Name", "")
                    r_no = research_step.get("Step No.", "Step: 1")
                    r_tool = self._tool_matcher.match_first_step(
                        r_name, research_step.get("Description", "")
                    )
                    if r_tool:
                        tool_matches[r_no] = {
                            "tool_name": r_tool,
                            "tool_chain": [r_tool],
                        }
                        logger.info(
                            f"[TOOL-MATCH] Research step '{r_name}' ({r_no}) -> tool '{r_tool}'"
                        )

                    # Pin creative brief step → creative-brief
                    b_name = brief_step.get("Step Name", "")
                    b_no = brief_step.get("Step No.", f"Step: {len(plan_steps)}")
                    b_tool = self._tool_matcher.match_last_step(
                        b_name, brief_step.get("Description", "")
                    )
                    if b_tool:
                        tool_matches[b_no] = {
                            "tool_name": b_tool,
                            "tool_chain": [b_tool],
                        }
                        logger.info(
                            f"[TOOL-MATCH] Brief step '{b_name}' ({b_no}) -> tool '{b_tool}'"
                        )

                except Exception as e:
                    logger.warning(
                        f"[TOOL-MATCH] Tool matching failed (non-fatal): {e}",
                        exc_info=True,
                    )
            else:
                # ========== Generic dynamic tool matching (non-market-research plans) ==========
                try:
                    from repositories.tenant_config_repository import (
                        TenantConfigRepository,
                    )

                    _tenant_config = TenantConfigRepository().get_tenant_config(
                        tenant_id
                    )
                    if _tenant_config:
                        logger.info(
                            "[TOOL-MATCH] Running generic dynamic tool matching via DynamicMCPToolMatcher"
                        )
                        tool_matches = await DynamicMCPToolMatcher().match_steps(
                            plan_steps, _tenant_config
                        )
                    else:
                        logger.warning(
                            f"[TOOL-MATCH] Tenant config not found for '{tenant_id}' — skipping dynamic matching"
                        )
                except Exception as e:
                    logger.warning(
                        f"[TOOL-MATCH] Dynamic tool matching failed (non-fatal): {e}",
                        exc_info=True,
                    )

            # ========== PHASE 2b: Agent matching ==========
            # Populate SubPhase from narrative markdown first, then resolve remaining
            if content:
                _populate_subphases_from_narrative(plan_steps, content)
            for _step in plan_steps:
                _sp = (_step.get("SubPhase") or "").strip()
                _ph = _step.get("Phase", "")
                _sn = _step.get("Step Name") or _step.get("step_name") or ""
                _step["SubPhase"] = _resolve_subphase_name(_sp, _ph, _sn)

            _exec_payload = await self.workflow_matching_service.get_serialised_matches_from_json_hybrid(
                workflow_payload=plan_steps,
                tenant_id=tenant_id,
                model_name=os.getenv("AGENT_MATCHING_MODEL"),
                matching_flags=matching_flags,
            )

            # ========== Enrich matches with toolMetadata from Phase 2a ==========
            # TODO - Market Research UMP - Demo (Not product due to scripted flow)
            # Build canonical lookup to handle key format mismatches
            from reinvention_ai_integration_hub.executor.mcp_tool_matcher import (
                _canonical_step_key as _csk,
            )

            canonical_tool_matches = {_csk(k): v for k, v in tool_matches.items()}
            tool_enriched_count = 0
            for _m in _exec_payload.get("matches", []):
                step_no = _m.get("stepNumber", "")
                tool_meta = tool_matches.get(step_no) or canonical_tool_matches.get(
                    _csk(step_no)
                )
                if tool_meta:
                    _m["toolMetadata"] = tool_meta
                    tool_enriched_count += 1
                    logger.info(
                        f"[TOOL-MATCH] Enriched match {step_no} with "
                        f"toolMetadata: {tool_meta['tool_name']} chain={tool_meta.get('tool_chain')}"
                    )
                if "stepName" in _m:
                    _m["step_name"] = _m.pop("stepName")
                if "stepDescription" in _m:
                    _m["step_description"] = _m.pop("stepDescription")

            # TODO - Market Research UMP - Demo: Debug logging for tool enrichment
            logger.info(
                f"[TOOL-MATCH] Enrichment complete: {tool_enriched_count}/{len(_exec_payload.get('matches', []))} "
                f"steps got toolMetadata, tool_matches keys={list(tool_matches.keys())}"
            )

            _payload_comment = f"\n\n<!-- EXECUTION_PAYLOAD ```json\n{json.dumps(_exec_payload)}\n``` -->"
            return _exec_payload, _payload_comment
        except Exception as _match_err:
            logger.warning(
                "[PLANNING] Workflow %s agent matching failed (non-fatal): %s",
                workflow_id,
                _match_err,
            )
            return None, None

    async def match_agent_for_context_event(
        self,
        context_event: dict,
        tenant_id: str,
        model: str,
        accumulated_matches: list,
    ) -> dict:
        """
        Run agent matching for the step described in a context event.

        Builds a WorkflowStep payload from the event's step info, calls
        WorkflowMatchingService, and returns the event with ``agent_matches``
        populated.  The caller's *accumulated_matches* list is extended
        in-place so that successive calls accumulate across steps.

        Returns the (possibly enriched) context_event — always safe to emit.
        """
        step_num = context_event.get("current_step")
        if not step_num:
            return context_event

        workflow_step = {
            "Phase": context_event.get("phase", "execution"),
            "PhaseDescription": context_event.get("phase_description", ""),
            "SubPhase": context_event.get("sub_phase", ""),
            "SubPhaseDescription": context_event.get("sub_phase_description", ""),
            "Step No.": f"Step: {step_num}",
            "Step Name": context_event.get("step_name", ""),
            "Description": context_event.get("step_description", ""),
        }

        try:
            matching_service = WorkflowMatchingService()
            step_matches = (
                await matching_service.get_serialised_matches_from_json_hybrid(
                    workflow_payload=[workflow_step],
                    tenant_id=tenant_id,
                    model_name=model,
                )
            )
            if step_matches.get("matches"):
                accumulated_matches.extend(step_matches["matches"])
                context_event["agent_matches"] = list(accumulated_matches)
                matched_name = (
                    step_matches["matches"][0]
                    .get("agentMetadata", {})
                    .get("agentName", "Unknown")
                )
                logger.info(
                    f"Matched agent for Step {step_num}: {matched_name} "
                    f"(total accumulated: {len(accumulated_matches)})"
                )
            else:
                logger.warning(f"No agent matches returned for Step {step_num}")
        except Exception as e:
            logger.error(
                f"Failed to match agent for Step {step_num}: {e}", exc_info=True
            )

        return context_event
