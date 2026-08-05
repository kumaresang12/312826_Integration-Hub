"""
Journey Builder Service
Handles journey building with MCP backend and tenant configuration.

This is a facade that delegates to focused sub-modules:
- ConversationIntentDetector: Detects user intents (approval, execution, PPT, etc.)
- WorkflowPlanParser: Parses LLM output into workflow plans and runs agent matching
- FormMetadataExtractor: Extracts structured form metadata from LLM responses
- DocumentProcessor: Handles document retrieval and context injection
- ContextBuilderService: Retrieves journey context from Enterprise Memory (RAG)
"""

import asyncio
import json
import logging
import os
import re
from collections import OrderedDict
from collections.abc import AsyncIterator, Awaitable, Callable
from datetime import datetime
from typing import TYPE_CHECKING, Any, Optional

from core.agentic_orchestrator import AgenticOrchestrator
from core.mcp_connector import MCPConnector
from core.mcp_executor import MCPExecutor
from core.planning_orchestrator import AgentActivityEmitter
from core.workflow_state_machine import InvalidTransitionError

from fastapi import HTTPException
from helpers.claude_skill_loader import (
    ClaudeSkillLoader,
    load_journey_builder_skill,
    load_ask_mode_skill,
)
from helpers.event_builder import EventBuilder, TaskResponse, TaskType
from helpers.metadata_builder import MetadataBuilder
from helpers.stream_response_builder import StreamResponseBuilder, summarize_thinking
from utils.control_team_event_emitter import (
    emit_control_team_event,
)
from models.chat_completion import (
    AgenticState,
    ChatCompletionRequest,
    ChatCompletionResponse,
    ChatMessage,
)
from models.context_builder import AskModeResult, ContextBuildResult, JourneyPhase
from models.evaluation import EvaluationPhase
from models.planning import Workflow, WorkflowState
from repositories.tenant_config_repository import TenantConfigRepository
from services.conversation_intent_detector import (
    ConversationIntentDetector,
    ExecutionIntentResult,
    UnifiedIntentResult,
    UnifiedRoutingResult,
)
from services.context_builder_service import (
    ContextBuilderService,
    detect_journey_phase,
    get_context_builder_service,
)
from services.conversation_builder_service import (
    ConversationBuilderService,
    get_conversation_builder_service,
)
from services.document_processor import DocumentProcessor
from services.form_metadata_extractor import FormMetadataExtractor
from services.planning_service import PlanningService, WorkflowNotFoundError
from reinvention_ai_integration_hub.repositories.sqlalchemy_workflow_repository import (
    SQLAlchemyWorkflowRepository,
)
from services.execution_service_client import (
    ExecutionServiceClient,
    get_execution_service_client,
)
from services.evaluation_service import get_evaluation_service
from ams import MethodOneTemplateService, stream_from_itsm_template, stream_itsm_turn2_acknowledgment
from services.workflow_matching_service import WorkflowMatchingService
from services.workflow_plan_parser import WorkflowPlanParser

from reinvention_ai_integration_hub.core.workflow_state_machine import (
    InvalidTransitionError as HubInvalidTransitionError,
)


def _requests_medical_medicine_agent(messages: list[Any]) -> bool:
    for message in messages:
        if getattr(message, "role", None) != "user":
            continue
        content = str(
            getattr(message, "text_content", None)
            or getattr(message, "content", None)
            or ""
        ).lower()
        if (
            "medical medicine agent" in content
            or "medical-medicine-async-001" in content
        ):
            return True
    return False


def _execution_conversation_summary_text(request: ChatCompletionRequest) -> str | None:
    summary_obj = getattr(request, "conversation_summary", None)
    if not summary_obj:
        return None
    summary = getattr(summary_obj, "summary", None)
    if not isinstance(summary, str):
        return None
    summary = summary.strip()
    return summary or None


async def _build_execution_conversation_summary(
    request: ChatCompletionRequest,
    tenant_config: "TenantConfig",
    transaction_id: str | None = None,
) -> str | None:
    """Resolve the conversation summary sent to the execution service.

    TEMPORARY: the UI-provided summary is not adequate for downstream payload
    preparation, so when IH_LOCAL_CONV_SUMMARY is enabled (default) we build
    our own summary from the full conversation history via
    ``ConversationSummarizer``. Falls back to the UI-provided summary when the
    local summarizer is disabled or returns nothing.

    REVERT: set IH_LOCAL_CONV_SUMMARY=false or restore the inline call to
    ``_execution_conversation_summary_text`` once the UI summary is fixed.
    """
    use_local = os.getenv("IH_LOCAL_CONV_SUMMARY", "true").strip().lower() != "false"
    if use_local:
        try:
            from services.conversation_summarizer import (
                get_conversation_summarizer,
            )

            local_summary = await get_conversation_summarizer().generate(
                messages=request.messages,
                tenant_config=tenant_config,
                transaction_id=transaction_id,
            )
            if local_summary:
                return local_summary
        except Exception as exc:  # noqa: BLE001 — never break execution
            logger.warning(
                "[CONV-SUMMARIZER] Local summary generation failed, "
                "falling back to UI summary: %s",
                exc,
                exc_info=True,
            )

    return _execution_conversation_summary_text(request)


def _state_dict_to_workflow(d: dict, journey_id: str | None = None) -> "Workflow":
    """
    Convert an executor get_journey_state() dict into the JB Workflow Pydantic model.

    This adapter means all 14+ ``wf.state == WorkflowState.X`` comparisons in
    journey_builder_service.py continue to work without any changes — the executor
    returns the same uppercase status strings (THINKING, PLAN_READY, APPROVED,
    COMPLETE) that WorkflowState enum values hold.
    """
    from models.planning import Workflow, WorkflowState

    raw_status = d.get("status", "THINKING")
    try:
        state = WorkflowState(raw_status)
    except ValueError:
        # Execution-phase statuses (running, success, failed) — treat as APPROVED
        # so JB does not re-enter planning gates after execution starts.
        state = WorkflowState.APPROVED

    wf_id = journey_id or d.get("journey_id", "")
    # Strip Temporal workflow-ID prefix if present (e.g. "journey-tenant-WF_123456_12" → "WF_123456_12")
    if wf_id and wf_id.startswith("journey-"):
        parts = wf_id.split("-", 2)
        wf_id = parts[2] if len(parts) == 3 else wf_id

    return Workflow(
        id=wf_id,
        tenant_id=d.get("tenant_id", ""),
        goal="",
        state=state,
        plan=d.get("plan"),
        execution_payload=d.get("payload") or d.get("execution_payload"),
        pending_questions_xml=d.get("pending_questions_xml"),
        clarification_answers=d.get("clarification_answers"),
        clarification_round=d.get("clarification_round", 0),
    )


if TYPE_CHECKING:
    from models.tenant_config import TenantConfig

logger = logging.getLogger(__name__)


def _summarize_structured_output(data, max_chars: int = 1000) -> str:
    """Convert structured output (dict/list) into a readable text summary.

    Extracts key fields and flattens nested structures so the LLM receives
    a human-readable digest rather than raw JSON.
    """
    if isinstance(data, dict):
        # Extract common meaningful keys first
        _priority_keys = [
            "summary", "result", "findings", "recommendation", "recommendations",
            "conclusion", "conclusions", "output", "answer", "description",
            "analysis", "assessment", "status", "message", "content", "text",
        ]
        parts = []
        for key in _priority_keys:
            if key in data and data[key]:
                val = data[key]
                if isinstance(val, str):
                    parts.append(f"{key}: {val[:500]}")
                elif isinstance(val, list):
                    items = [str(i)[:200] for i in val[:10]]
                    parts.append(f"{key}: " + "; ".join(items))
                elif isinstance(val, dict):
                    parts.append(f"{key}: {json.dumps(val, default=str)[:400]}")
        # Add remaining keys briefly
        for key, val in data.items():
            if key in _priority_keys or key.startswith("_"):
                continue
            if len("\n".join(parts)) > max_chars:
                break
            if isinstance(val, str) and val:
                parts.append(f"{key}: {val[:300]}")
            elif isinstance(val, (int, float, bool)):
                parts.append(f"{key}: {val}")
            elif isinstance(val, list) and val:
                parts.append(f"{key}: [{len(val)} items]")
        result = "\n".join(parts)
        return result[:max_chars] if result else json.dumps(data, default=str)[:max_chars]
    elif isinstance(data, list):
        if not data:
            return "(empty list)"
        parts = []
        for i, item in enumerate(data[:15]):
            if isinstance(item, dict):
                summary_fields = item.get("summary") or item.get("name") or item.get("title") or item.get("result")
                if summary_fields:
                    parts.append(f"  {i+1}. {summary_fields}")
                else:
                    parts.append(f"  {i+1}. {json.dumps(item, default=str)[:200]}")
            else:
                parts.append(f"  {i+1}. {str(item)[:200]}")
        if len(data) > 15:
            parts.append(f"  ... and {len(data) - 15} more items")
        result = "\n".join(parts)
        return result[:max_chars]
    return str(data)[:max_chars]


def _format_workflow_context(ctx: dict, max_chars: int = 8000) -> str:
    """
    Format a workflow context dict into a structured text block for the LLM.

    The output is wrapped in sentinel tags that the LLM skill uses as its
    sole source of truth.  Step results are rendered as an ordered list so
    the model can quickly find per-step outcomes.
    """
    if not ctx:
        return ""

    lines: list[str] = [
        "[WORKFLOW EXECUTION CONTEXT START]",
        f"Journey ID : {ctx.get('journey_id', 'unknown')}",
        f"Status     : {ctx.get('status', 'unknown')}",
        f"Progress   : {ctx.get('steps_completed', 0)}/{ctx.get('total_steps', 0)} steps completed"
        f"  |  Failed: {ctx.get('steps_failed', 0)}"
        f"  |  Skipped: {ctx.get('steps_skipped', 0)}",
    ]
    if ctx.get("current_step"):
        lines.append(f"Current step: {ctx['current_step']}")
    if ctx.get("created_at"):
        lines.append(f"Started     : {ctx['created_at']}")
    if ctx.get("updated_at"):
        lines.append(f"Last updated: {ctx['updated_at']}")

    # Plan (step definitions)
    plan = ctx.get("plan")
    if plan:
        lines.append("")
        lines.append("--- PLAN (Step Definitions) ---")
        phases = plan.get("phases", [])
        if phases:
            for ph in phases:
                lines.append(f"Phase: {ph.get('name', ph.get('id', ''))}")
                for st in ph.get("steps", []):
                    tool = st.get("tool", st.get("agent", ""))
                    lines.append(
                        f"  Step [{st.get('id', '')}] {st.get('name', '')} — tool: {tool}"
                    )
        else:
            # Flat steps format
            for st in plan.get("steps", []):
                tool = st.get("tool", st.get("agent", ""))
                lines.append(
                    f"  Step [{st.get('id', '')}] {st.get('name', '')} — tool: {tool}"
                )

    # Step results
    step_results: dict = ctx.get("step_results", {})
    if step_results:
        lines.append("")
        lines.append("--- STEP RESULTS ---")
        for step_id, result in step_results.items():
            status_icon = {"success": "✅", "failed": "❌", "skipped": "⏭"}.get(
                result.get("status", ""), "❓"
            )
            lines.append(
                f"{status_icon} Step [{step_id}] {result.get('status', 'unknown').upper()}"
                + (
                    f" ({result.get('duration_ms', 0)} ms)"
                    if result.get("duration_ms")
                    else ""
                )
            )
            if result.get("output"):
                output_raw = result["output"]
                # Sanitize structured outputs into readable text for the LLM
                if isinstance(output_raw, (dict, list)):
                    output_str = _summarize_structured_output(output_raw)
                else:
                    output_str = str(output_raw)[:1500]
                lines.append(f"   Output  : {output_str}")
            if result.get("error"):
                lines.append(f"   Error   : {result['error']}")

    lines.append("[WORKFLOW EXECUTION CONTEXT END]")

    full_text = "\n".join(lines)
    if len(full_text) > max_chars:
        full_text = full_text[:max_chars] + "\n... [context truncated]"
    return full_text


# ── Ask-mode question classifier ─────────────────────────────────────────────
# Used inside the ask_mode branch to decide whether the user is asking about
# a specific executed workflow (→ route to Workflow Ask Mode) or a general
# enterprise knowledge question (→ use enterprise memory as usual).

_JOURNEY_ID_RE = re.compile(
    r"\bWF_\d{6}_\d{2}\b"
)

_WORKFLOW_QUESTION_KEYWORDS = {
    "workflow",
    "journey",
    "execution",
    "executed",
    "ran",
    "step",
    "phase",
    "result",
    "output",
    "status",
    "completed",
    "failed",
    "success",
    "summary",
    "how many steps",
    "what happened",
    "what did",
    "how did",
    "tell me about",
    "explain the",
    "which steps",
    "step output",
    "step result",
    "journey result",
}


def _extract_journey_id_from_history(messages: list) -> str | None:
    """Scan all conversation messages for a journey ID; return the most recent one."""
    last_found: str | None = None
    for msg in messages:
        text: str = ""
        if hasattr(msg, "text_content"):
            text = msg.text_content or ""
        elif isinstance(getattr(msg, "content", None), str):
            text = msg.content or ""
        m = _JOURNEY_ID_RE.search(text)
        if m:
            last_found = m.group(0)
    return last_found


def _is_workflow_question(messages: list) -> bool:
    """Return True when the latest user message appears to be about a workflow execution."""
    for msg in reversed(messages):
        if getattr(msg, "role", None) == "user":
            text: str = ""
            if hasattr(msg, "text_content"):
                text = msg.text_content or ""
            elif isinstance(getattr(msg, "content", None), str):
                text = msg.content or ""
            text_lower = text.lower()
            return any(kw in text_lower for kw in _WORKFLOW_QUESTION_KEYWORDS)
    return False


MCP_PASSTHROUGH_PROMPT = load_journey_builder_skill(mode="conversational")
logger.info("🧩 Journey Builder skill loaded from skills/journey_builder.md")
logger.info(f"Skill size: {len(MCP_PASSTHROUGH_PROMPT)} characters")


class JourneyBuilderService:
    """
    Facade for journey building with MCP backend and tenant configuration.

    Delegates to focused sub-modules for:
    - Intent detection (ConversationIntentDetector)
    - Workflow plan parsing & agent matching (WorkflowPlanParser)
    - Form metadata extraction (FormMetadataExtractor)
    - Document processing (DocumentProcessor)
    """

    def __init__(self):
        self.tenant_repo = TenantConfigRepository()

        # Initialize workflow matching service for agent assignment
        self.workflow_matching_service = WorkflowMatchingService()

        # ── Extracted sub-modules ─────────────────────────────────────────
        self._intent_detector = ConversationIntentDetector()
        self._plan_parser = WorkflowPlanParser(self.workflow_matching_service)
        self._form_extractor = FormMetadataExtractor()
        self._doc_processor = DocumentProcessor()
        self._context_builder = get_context_builder_service()
        self._conversation_builder = get_conversation_builder_service()
        self._template_service = MethodOneTemplateService()

        # Cache for proactive proven_journey_preview results keyed by conversation_id
        # Allows MethodOne selection to reuse the pre-fetched MCP result
        # Bounded to 256 entries — oldest evicted on overflow.
        self._preview_cache: OrderedDict = OrderedDict()
        self._preview_cache_max = 256
        # HITL: tracks the active Temporal workflow_id per conversation so that
        # subsequent chat messages ("run only Phase 1", "approved") can be routed
        # as signals.  Keyed by "{tenant_id}:{conversation_id}" to isolate
        # independent chat sessions for the same tenant.
        self._active_temporal_workflows: dict[str, str] = {}
        # Journey completion tracking: cumulative step counts across partial runs,
        # keyed by workflow_id so each workflow has isolated counters.
        self._steps_completed_per_workflow: dict[str, int] = {}
        self._total_payload_steps_per_workflow: dict[str, int] = {}
        # NOTE: workflow_id resolution is now fully payload-driven — we scan
        # the conversation for <!-- workflow_id: WF_xxx --> markers.  No in-memory
        # dict is needed; if no marker is found → new journey.

        # journey_source ("Method1" or "LLM") is persisted in Temporal workflow
        # state and read back on demand.  No local in-memory map — avoids
        # stale/inconsistent state across pods.

        # Initialize workflow repository (Postgres) once and reuse across requests.
        # Skip DB connection entirely in mock/local mode to avoid timeouts.
        mock_mode = os.getenv("MOCK_CONFIG", "false").lower().strip() == "true"
        if mock_mode:
            logger.info(
                "[JOURNEY_BUILDER] MOCK_CONFIG=true — skipping SQLAlchemyWorkflowRepository"
            )
            self.workflow_repo = None
        else:
            try:
                self.workflow_repo = SQLAlchemyWorkflowRepository()
                logger.info(
                    "[JOURNEY_BUILDER] SQLAlchemyWorkflowRepository initialized"
                )
            except Exception as e:
                logger.warning(
                    "[JOURNEY_BUILDER] Failed to initialize SQLAlchemyWorkflowRepository, falling back to in-memory: %s",
                    e,
                )
                self.workflow_repo = None

    async def create_cached_hit_workflow_id(
        self,
        tenant_id: str,
        cached_payload: str,
        previous_workflow_id: str | None = None,
        subject_token: str | None = None,
    ) -> str | None:
        """Reserve a fresh journey ID for a Redis cache hit via Execution Service."""
        try:
            execution_payload = self._extract_cached_payload_field(
                cached_payload,
                "execution_payload",
            )
            plan = self._extract_cached_payload_field(cached_payload, "plan")

            planning_svc = get_execution_service_client()
            created = await planning_svc.create_journey(
                tenant_id=tenant_id,
                token=subject_token,
            )
            new_workflow_id = str(
                created.get("journey_id") or created.get("workflow_id") or ""
            ).strip()
            if not new_workflow_id:
                logger.warning(
                    "[LLM_CACHE][workflow_id] cache_hit create_journey returned no id tenant=%s response=%s",
                    tenant_id,
                    created,
                )
                return None

            logger.info(
                "[LLM_CACHE][workflow_id] cache_hit reserved workflow_id tenant=%s previous_workflow_id=%s new_workflow_id=%s",
                tenant_id,
                previous_workflow_id,
                new_workflow_id,
            )

            if isinstance(execution_payload, dict):
                patched_execution_payload = self._replace_cached_workflow_id_refs(
                    execution_payload,
                    previous_workflow_id,
                    new_workflow_id,
                )
                patched_plan = self._replace_cached_workflow_id_refs(
                    plan if isinstance(plan, dict) else {},
                    previous_workflow_id,
                    new_workflow_id,
                )
                try:
                    await planning_svc.attach_plan(
                        tenant_id=tenant_id,
                        journey_id=new_workflow_id,
                        plan_data={
                            "plan": (
                                patched_plan if isinstance(patched_plan, dict) else {}
                            ),
                            "execution_payload": patched_execution_payload,
                        },
                        token=subject_token,
                    )
                    logger.info(
                        "[LLM_CACHE][workflow_id] cache_hit attached cached payload tenant=%s workflow_id=%s",
                        tenant_id,
                        new_workflow_id,
                    )
                except Exception as attach_exc:
                    logger.warning(
                        "[LLM_CACHE][workflow_id] cache_hit payload attach failed tenant=%s workflow_id=%s error=%s",
                        tenant_id,
                        new_workflow_id,
                        attach_exc,
                    )

            return new_workflow_id
        except Exception as exc:
            logger.warning(
                "[LLM_CACHE][workflow_id] cache_hit workflow id reservation failed tenant=%s previous_workflow_id=%s error=%s",
                tenant_id,
                previous_workflow_id,
                exc,
            )
            return None

    @classmethod
    def _extract_cached_payload_field(cls, cached_payload: str, field_name: str):
        for item in cls._iter_cached_payload_json(cached_payload):
            found = cls._find_field_recursive(item, field_name)
            if found is not None:
                return found

        if field_name != "execution_payload":
            return None

        match = re.search(
            r"EXECUTION_PAYLOAD[\s\S]*?```json\s*([\s\S]*?)```",
            cached_payload or "",
            re.I,
        )
        if not match:
            return None
        try:
            parsed = json.loads(match.group(1).strip())
        except Exception:
            return None
        return parsed if isinstance(parsed, dict) else None

    @staticmethod
    def _iter_cached_payload_json(cached_payload: str):
        try:
            yield json.loads(cached_payload)
        except Exception:
            pass

        for raw_line in (cached_payload or "").splitlines():
            line = raw_line.strip()
            if not line.startswith("data:"):
                continue
            data = line[5:].strip()
            if not data or data == "[DONE]":
                continue
            try:
                yield json.loads(data)
            except Exception:
                continue

    @classmethod
    def _find_field_recursive(cls, value, field_name: str):
        if isinstance(value, dict):
            if field_name in value:
                return value[field_name]
            for child in value.values():
                found = cls._find_field_recursive(child, field_name)
                if found is not None:
                    return found
        elif isinstance(value, list):
            for child in value:
                found = cls._find_field_recursive(child, field_name)
                if found is not None:
                    return found
        return None

    @classmethod
    def _replace_cached_workflow_id_refs(
        cls,
        value,
        previous_workflow_id: str | None,
        new_workflow_id: str,
    ):
        if isinstance(value, dict):
            return {
                key: cls._replace_cached_workflow_id_refs(
                    child,
                    previous_workflow_id,
                    new_workflow_id,
                )
                for key, child in value.items()
            }
        if isinstance(value, list):
            return [
                cls._replace_cached_workflow_id_refs(
                    child,
                    previous_workflow_id,
                    new_workflow_id,
                )
                for child in value
            ]
        if isinstance(value, str) and previous_workflow_id:
            return value.replace(previous_workflow_id, new_workflow_id)
        return value

    def _conversation_has_context_form(self, messages: list) -> bool:
        """Check if the most recent journey-builder assistant message has a context form.

        Scans backward through assistant messages, skipping ask-mode responses
        (no ```json blocks), to find the last journey-builder response.  Returns
        True if that response contains a context-gathering form (JSON with
        "question" key).  This is used to detect when a user in ask-mode is
        actually answering a context-form question from a prior agent turn.
        """
        return self._extract_last_context_form(messages) is not None

    def _extract_last_context_form(self, messages: list) -> str | None:
        """Return the raw ```json ... ``` block of the last context form, or None."""
        import re as _re

        for msg in reversed(messages):
            if getattr(msg, "role", None) != "assistant":
                continue
            content = getattr(msg, "content", None) or ""
            if isinstance(content, list):
                content = " ".join(
                    block.get("text", "")
                    for block in content
                    if isinstance(block, dict)
                )
            if not content:
                continue
            # Journey-builder messages have ```json blocks; ask-mode messages don't
            if not _re.search(r"```\s*json", content, _re.IGNORECASE):
                continue
            # Found a journey-builder response — check for context form
            for match in _re.finditer(
                r"```\s*json\s*\n?([\s\S]*?)```", content, _re.IGNORECASE
            ):
                raw = match.group(1).strip()
                try:
                    parsed = json.loads(raw)
                except Exception:
                    continue
                if (
                    isinstance(parsed, dict)
                    and "question" in parsed
                    and "metadata" not in parsed
                ):
                    return match.group(0)
            return None
        return None

    def _inject_passthrough_prompt(self, request: ChatCompletionRequest) -> None:
        """Inject MCP passthrough system prompt into the request messages"""
        self._doc_processor.inject_passthrough_prompt(request)

    async def _detect_and_inject_prompt(
        self,
        request: ChatCompletionRequest,
        tenant_config: "TenantConfig",
    ) -> None:
        """Detect the appropriate skill via LLM, then inject the system prompt.

        Calls ``detect_skill_for_request`` to classify which specialized skill
        (if any) should handle this request. The result is stored on
        ``request.active_skill`` and used by ``inject_passthrough_prompt`` to
        load the correct skill file.
        """
        if not getattr(request, "active_skill", None):
            detected = await self._doc_processor.detect_skill_for_request(
                request, tenant_config
            )
            if detected:
                try:
                    request.active_skill = detected
                except Exception:
                    pass
        self._doc_processor.inject_passthrough_prompt(request)

    @staticmethod
    def _session_key(tenant_id: str, conversation_id: str | None) -> str:
        """Build a composite key that isolates per-conversation state.

        Falls back to tenant_id alone when conversation_id is not provided,
        preserving backward compatibility with older clients.
        """
        if conversation_id:
            return f"{tenant_id}:{conversation_id}"
        return tenant_id

    async def _retrieve_and_inject_journey_context(
        self,
        request: ChatCompletionRequest,
        phase: JourneyPhase,
        subject_token: str | None = None,
        tenant_config: Optional["TenantConfig"] = None,
        transaction_id: str | None = None,
        product_caller: str | None = None,
        trace_id: str | None = None,
    ) -> ContextBuildResult | None:
        """Retrieve journey context from Enterprise Memory and inject into the request.

        Returns ContextBuildResult if context was successfully retrieved and injected,
        or None if retrieval was skipped or failed.
        """
        logger.info(
            "[CONTEXT_BUILDER] _retrieve_and_inject called — phase=%s, "
            "has_subject_token=%s, has_tenant_config=%s",
            phase.value,
            subject_token is not None,
            tenant_config is not None,
        )
        if not self._context_builder.should_retrieve(phase):
            logger.info(
                "[CONTEXT_BUILDER] Skipping retrieval — phase=%s not active",
                phase.value,
            )
            return None

        try:
            logger.info(
                "[CONTEXT_BUILDER] Calling build_context_with_metadata — phase=%s, msg_count=%d",
                phase.value,
                len(request.messages) if request.messages else 0,
            )
            context_result = await self._context_builder.build_context_with_metadata(
                messages=request.messages,
                phase=phase,
                subject_token=subject_token,
                tenant_config=tenant_config,
                transaction_id=transaction_id,
                product_caller=product_caller,
                trace_id=trace_id,
                conversation_summary=request.conversation_summary.to_context_text() if request.conversation_summary else None,
            )
            if context_result.formatted_context:
                DocumentProcessor.inject_journey_context(
                    request, context_result.formatted_context
                )
                logger.info(
                    "[CONTEXT_BUILDER] Journey context injected — phase=%s, chars=%d, "
                    "has_sa_plan=%s, method_one=%s, selected_sa=%s, sa_plan_steps=%d",
                    phase.value,
                    len(context_result.formatted_context),
                    context_result.has_sa_plan,
                    context_result.method_one_retrieval,
                    context_result.selected_sa,
                    len(context_result.sa_plan) if context_result.sa_plan else 0,
                )
                return context_result

            logger.info(
                "[CONTEXT_BUILDER] No context returned for phase=%s "
                "(method_one=%s, has_sa_plan=%s)",
                phase.value,
                context_result.method_one_retrieval,
                context_result.has_sa_plan,
            )
            return None

        except Exception as exc:
            logger.error(
                "[CONTEXT_BUILDER] Failed for phase=%s: %s",
                phase.value,
                exc,
                exc_info=True,
            )
            if not self._context_builder.config.fallback_to_llm_only:
                raise
            logger.warning("[CONTEXT_BUILDER] Falling back to LLM-only (no EM context)")
            return None

    async def chat_completion(
        self,
        tenant_id: str,
        request: ChatCompletionRequest,
        transaction_id: str | None = None,
        product_caller: str | None = None,
        subject_token: str | None = None,
        trace_id: str | None = None,
    ) -> ChatCompletionResponse:
        """
        Create chat completion using tenant-specific config with MCP backend.

        Uses AgenticOrchestrator for agentic mode (RIAI-937):
        - Manages IH → LiteLLM → MCP flow
        - Handles tool execution loop
        - Returns options to Canvas when user decision needed
        - Continues until terminal state

        Args:
            tenant_id: Tenant identifier
            request: Chat completion request
            transaction_id: Transaction ID for tracking
            product_caller: Product caller identifier

        Returns:
            ChatCompletionResponse with agentic_metadata if agentic mode
        """
        try:
            # Get tenant configuration
            tenant_config = self.tenant_repo.get_tenant_config(tenant_id)

            if not tenant_config:
                raise HTTPException(
                    status_code=404, detail=f"Tenant not found: {tenant_id}"
                )

            # Use client-supplied model if provided; fall back to env var.
            # If the tenant has an allowlist, validate the chosen model against it.
            # "auto" bypasses the allowlist — it is a routing keyword, not a real model ID.
            model_from_env = os.getenv("CHAT_MODEL", "auto")
            chosen_model = request.model or model_from_env
            if chosen_model.lower() != "auto" and (
                tenant_config.allowed_models
                and chosen_model not in tenant_config.allowed_models
            ):
                raise HTTPException(
                    status_code=400,
                    detail=(
                        f"Model '{chosen_model}' is not in the allowed model list for this tenant. "
                        f"Available: {tenant_config.allowed_models}"
                    ),
                )
            request.model = chosen_model

            # ── Project Context: parse, clean, inject metadata & retrieve docs ──
            _project_ctx = ContextBuilderService.parse_project_context(request.messages)
            if _project_ctx:
                for _msg in request.messages:
                    if (
                        _msg.role == "user"
                        and isinstance(_msg.content, str)
                        and "<!-- PROJECT_CONTEXT" in _msg.content
                    ):
                        _msg.content = (
                            ContextBuilderService.clean_project_context_from_content(
                                _msg.content
                            )
                        )
                DocumentProcessor.inject_project_context(request, _project_ctx)
                if _project_ctx.documents:
                    _proj_doc_ctx = (
                        await self._context_builder.retrieve_project_documents(
                            _project_ctx,
                            request.messages,
                            subject_token=subject_token,
                            transaction_id=transaction_id,
                            product_caller=product_caller,
                            trace_id=trace_id,
                        )
                    )
                    if _proj_doc_ctx:
                        DocumentProcessor.inject_journey_context(request, _proj_doc_ctx)

            # ── Chat Context: parse, clean, retrieve & inject uploaded docs ──
            _chat_ctx = ContextBuilderService.parse_chat_context(request.messages)
            if _chat_ctx:
                for _msg in request.messages:
                    if (
                        _msg.role == "user"
                        and isinstance(_msg.content, str)
                        and "<!-- CHAT_CONTEXT" in _msg.content
                    ):
                        _msg.content = (
                            ContextBuilderService.clean_chat_context_from_content(
                                _msg.content
                            )
                        )
                if _chat_ctx.documents:
                    _chat_doc_ctx = await self._context_builder.retrieve_chat_documents(
                        _chat_ctx,
                        request.messages,
                        subject_token=subject_token,
                        transaction_id=transaction_id,
                        product_caller=product_caller,
                        tenant_config=tenant_config,
                        trace_id=trace_id,
                    )
                    if _chat_doc_ctx:
                        _domain_hint = ContextBuilderService.build_doc_domain_hint(
                            _chat_doc_ctx, request.messages
                        )
                        if _domain_hint:
                            DocumentProcessor.inject_journey_context(
                                request, _domain_hint
                            )
                        DocumentProcessor.inject_journey_context(request, _chat_doc_ctx)

            # Honor explicit client-supplied mode flags BEFORE skill
            # detection so non-streaming ask_mode / itsm_mode requests
            # land on the correct skill file (ask_mode.md / itsm_engineering.md)
            # even when prompt-based routing is disabled.
            if getattr(request, "itsm_mode", False) and not getattr(
                request, "active_skill", None
            ):
                try:
                    request.active_skill = "itsm_engineering"
                    logger.info(
                        "[SKILL_ROUTING] [non-stream] itsm_mode=True — "
                        "pinning active_skill='itsm_engineering'"
                    )
                except Exception:
                    pass

            # Detect skill (honors ask_mode / itsm_mode / env toggle internally)
            # and inject system prompt.
            await self._detect_and_inject_prompt(request, tenant_config)

            logger.info(
                f"Chat completion for tenant: {tenant_id}, model: {request.model}, "
                f"agentic_mode: {request.agentic_mode}, ask_mode: {getattr(request, 'ask_mode', False)}, "
                f"itsm_mode: {getattr(request, 'itsm_mode', False)}, "
                f"active_skill: {getattr(request, 'active_skill', None)}, "
                f"txn: {transaction_id}, "
                f"documents: {len(request.documents) if request.documents else 0}"
            )

            # Check if agentic mode is enabled (RIAI-937)
            if request.agentic_mode and tenant_config.agentic_mode_enabled:
                # Use AgenticOrchestrator for decision loop
                orchestrator = AgenticOrchestrator(
                    tenant_config=tenant_config,
                    transaction_id=transaction_id,
                    product_caller=product_caller,
                )
                response = await orchestrator.run(request)
                logger.info(
                    f"Agentic completion for tenant: {tenant_id}, state: {response.agentic_metadata.state if response.agentic_metadata else 'none'}"
                )
            else:
                # Fallback to simple single-call mode (non-agentic)
                connector = MCPConnector(
                    tenant_config=tenant_config,
                    transaction_id=transaction_id,
                    product_caller=product_caller,
                )
                response = await connector.chat_completion(request)
                logger.info(f"Simple completion for tenant: {tenant_id}")

            return response

        except HTTPException:
            raise
        except Exception as e:
            logger.error(
                f"Error in journey builder chat completion: {e!s}", exc_info=True
            )
            raise HTTPException(
                status_code=500, detail=f"Error processing request: {e!s}"
            )

    async def chat_completion_stream(
        self,
        tenant_id: str,
        request: ChatCompletionRequest,
        transaction_id: str | None = None,
        product_caller: str | None = None,
        custom_metadata: dict | None = None,
        subject_token: str | None = None,
        trace_id: str | None = None,
    ) -> AsyncIterator[str]:
        """
        Create streaming chat completion with MCP backend
        Uses StreamResponseBuilder to intercept and add metadata

        For agentic mode (RIAI-937): Uses AgenticOrchestrator which runs
        the full decision loop non-streaming, then converts to SSE stream

        Args:
            tenant_id: Tenant identifier
            request: Chat completion request
            transaction_id: Transaction ID for tracking
            product_caller: Product caller identifier
            custom_metadata: Additional custom metadata to include in events

        Yields:
            Server-Sent Events stream with metadata
        """
        try:
            # Get tenant configuration
            tenant_config = self.tenant_repo.get_tenant_config(tenant_id)

            if not tenant_config:
                raise HTTPException(
                    status_code=404, detail=f"Tenant not found: {tenant_id}"
                )

            # Session key isolates in-memory state per (tenant, conversation).
            _skey = self._session_key(tenant_id, request.conversation_id)

            # HITL: if there is an active Temporal workflow paused waiting for a step
            # approval signal, intercept this message and route it as a signal.
            # (Step selection is now handled inline at execution time via NLP, not via
            # a separate message — see _inline_selection detection further below.)
            #
            # Generated by GitHub Copilot
            # BYPASS: ask_mode and workflow_ask_mode are explicit user-initiated actions
            # (clicking the Ask Mode button). They must NEVER be intercepted by HITL,
            # regardless of whether execution is active. Routing them as HITL signals
            # would silently swallow the question and break the ask-mode experience.
            _skip_hitl = getattr(request, "ask_mode", False) or getattr(
                request, "workflow_ask_mode", False
            )
            active_wf_id = self._active_temporal_workflows.get(_skey)
            if active_wf_id and not _skip_hitl:
                last_user_content = ""
                for msg in reversed(request.messages):
                    if msg.role == "user":
                        last_user_content = msg.content or ""
                        break

                decision_intent = (
                    await self._intent_detector.detect_step_decision_intent(
                        last_user_content, tenant_config
                    )
                )
                if decision_intent:
                    try:
                        _exec_client = get_execution_service_client()
                        state = await _exec_client.get_journey_state(
                            tenant_id=tenant_id,
                            journey_id=active_wf_id,
                            token=subject_token,
                        )
                        step_id_awaiting = state.get("awaiting_approval_for")
                        if step_id_awaiting:
                            await _exec_client.send_journey_input(
                                tenant_id=tenant_id,
                                journey_id=active_wf_id,
                                signal=(
                                    "resume"
                                    if decision_intent["decision"] == "approved"
                                    else "pause"
                                ),
                                step_id=step_id_awaiting,
                                comment=decision_intent.get("comment"),
                                token=subject_token,
                            )
                            logger.info(
                                f"HITL: approval '{decision_intent['decision']}' sent "
                                f"for step {step_id_awaiting} in workflow {active_wf_id}"
                            )
                            ack = {
                                "type": "content",
                                "content": (
                                    f"Decision recorded — "
                                    f"{decision_intent['decision']} for step {step_id_awaiting}."
                                ),
                            }
                            yield f"data: {json.dumps(ack)}\n\n"
                            return
                    except Exception as _hitl_err:
                        logger.error(
                            "HITL: approval signal failed: %s",
                            _hitl_err,
                            exc_info=True,
                        )
                        _hitl_detail = str(_hitl_err)
                        try:
                            import httpx as _httpx

                            if isinstance(_hitl_err, _httpx.HTTPStatusError):
                                _hitl_detail = _hitl_err.response.text or _hitl_detail
                        except Exception:
                            pass
                        err_msg = f"Failed to record step decision: {_hitl_detail}. Please try again."
                        yield f"data: {json.dumps({'type': 'content', 'content': err_msg})}\n\n"
                        yield "data: [DONE]\n\n"
                        return

            # ── Ask Mode pre-classification ───────────────────────────────────
            # When the user is in ask_mode, classify the question before entering
            # the enterprise memory pipeline.  If the question is about a specific
            # executed workflow (workflow keywords + a journey ID in conversation
            # history), redirect to Workflow Ask Mode instead so the answer is
            # grounded in Temporal execution data rather than enterprise memory.
            if getattr(request, "ask_mode", False):
                # Step 1: Try to find a journey ID from conversation history
                _wf_journey_from_history = _extract_journey_id_from_history(
                    request.messages
                )

                # Step 2: Fallback — check active temporal workflows for this session
                if not _wf_journey_from_history:
                    _wf_journey_from_history = self._active_temporal_workflows.get(
                        _skey
                    )
                    if _wf_journey_from_history:
                        logger.info(
                            "[ASK_MODE] Journey ID from active temporal workflows: %s",
                            _wf_journey_from_history,
                        )

                # Step 3: Fallback — check workflow_id markers in assistant messages
                if not _wf_journey_from_history:
                    _wf_journey_from_history = self._extract_workflow_id_from_context(
                        request, tenant_id, request.conversation_id
                    )
                    if _wf_journey_from_history:
                        logger.info(
                            "[ASK_MODE] Journey ID from workflow_id markers: %s",
                            _wf_journey_from_history,
                        )

                # Step 4: If a journey ID exists, classify the query systematically
                if _wf_journey_from_history:
                    # Fast path: obvious workflow keywords skip LLM call
                    if _is_workflow_question(request.messages):
                        logger.info(
                            "[ASK_MODE] Keyword match — routing to Workflow Ask Mode (journey=%s)",
                            _wf_journey_from_history,
                        )
                        request.workflow_ask_mode = True
                        request.workflow_journey_id = _wf_journey_from_history
                        request.ask_mode = False
                    else:
                        # LLM-based classification for nuanced queries
                        _query_type = (
                            await self._intent_detector.classify_ask_mode_query(
                                request.messages, tenant_config,
                                conversation_summary=request.conversation_summary.to_context_text() if request.conversation_summary else None,
                            )
                        )
                        if _query_type == "workflow":
                            logger.info(
                                "[ASK_MODE] LLM classified as workflow question (journey=%s) — routing to Workflow Ask Mode",
                                _wf_journey_from_history,
                            )
                            request.workflow_ask_mode = True
                            request.workflow_journey_id = _wf_journey_from_history
                            request.ask_mode = False
                        else:
                            logger.info(
                                "[ASK_MODE] LLM classified as general question — staying in Ask Mode",
                            )

            # ── Conversation Builder: non-deterministic conversational flows ─
            # Intercepts ticket-browsing requests (e.g. "show me assigned tickets")
            # and routes them through the ConversationBuilderService. When the
            # user selects a ticket to resolve, the conversation builder emits
            # a handoff marker and control returns here on the next turn — the
            # ITSM journey skill picks up the selected ticket automatically.
            _conv_builder = self._conversation_builder
            _is_in_conv_flow = _conv_builder.is_in_conversation_flow(request.messages)

            # Check if there's already a workflow_id — don't intercept
            _has_workflow = any(
                "<!-- workflow_id:" in (msg.content or "") for msg in request.messages
            )

            # Always classify intent so ticket-related requests route to
            # the conversation builder even when a workflow exists.
            tenant_config = self.tenant_repo.get_tenant_config(tenant_id)
            if tenant_config:
                _intent_result = await _conv_builder.classify_user_intent(
                    request, tenant_config
                )
            else:
                _intent_result = {"intent": "other", "confidence": 0.0}

            _intent = _intent_result.get("intent", "other")
            _is_ticket_related = _conv_builder.is_ticket_related_intent(_intent_result)

            if _is_ticket_related or _is_in_conv_flow:
                # Check for handoff — previous turn handed off
                _handoff_ticket = _conv_builder.detect_handoff_in_history(
                    request.messages
                )

                if _handoff_ticket and not _is_ticket_related:
                    # A previous turn handed off to ITSM journey
                    logger.info(
                        "[CONVERSATION_BUILDER] Handoff detected — injecting "
                        "ticket %s into ITSM journey flow",
                        _handoff_ticket,
                    )
                    # Let the normal journey flow proceed
                elif _intent == "ticket_resolve":
                    # User wants to resolve a specific ticket — inject into
                    # ITSM journey flow directly
                    _ticket_number = _intent_result.get("incident_number", "")
                    if _ticket_number:
                        logger.info(
                            "[CONVERSATION_BUILDER] Ticket resolve detected — "
                            "injecting %s into ITSM journey flow",
                            _ticket_number,
                        )
                        for msg in reversed(request.messages):
                            if msg.role == "user":
                                msg.content = (
                                    f"Resolve incident {_ticket_number}. "
                                    f"Please investigate and fix this ServiceNow incident."
                                )
                                break
                        # Pre-set active_skill so LLM skill detection is skipped
                        try:
                            request.active_skill = "itsm_engineering"
                        except Exception:
                            pass
                        # Fall through to normal journey flow
                elif _is_in_conv_flow and not _is_ticket_related:
                    # User was in a conversation flow but their current
                    # message is no longer ticket-related (e.g. "build me
                    # an angular to react migration journey").  Break out
                    # of the conversation flow and fall through to the
                    # normal journey builder.
                    logger.info(
                        "[CONVERSATION_BUILDER] Breaking out of conv flow — "
                        "intent=%s is not ticket-related, falling through "
                        "to journey builder",
                        _intent,
                    )
                    # Fall through to normal journey flow
                else:
                    # Route to the conversation builder for browsing
                    logger.info(
                        "[CONVERSATION_BUILDER] Routing to conversation flow — "
                        "intent=%s, in_flow=%s",
                        _intent,
                        _is_in_conv_flow,
                    )
                    # Set model
                    model_from_env = os.getenv("CHAT_MODEL", "auto")
                    request.model = request.model or model_from_env

                    async for event in _conv_builder.handle_conversation_turn(
                        tenant_id=tenant_id,
                        request=request,
                        tenant_config=tenant_config,
                        intent_result=_intent_result,
                        transaction_id=transaction_id,
                        product_caller=product_caller,
                        subject_token=subject_token,
                    ):
                        yield event
                    return

            # ── Explicit client-supplied mode flags ──────────────────────
            # Honored ALWAYS, irrespective of ENABLE_PROMPT_BASED_ROUTING.
            # If the caller explicitly sets itsm_mode=True and no skill
            # has been chosen yet, pin the ITSM journey skill so it loads
            # itsm_engineering.md instead of the default SKILL_SET skill.
            if getattr(request, "itsm_mode", False) and not getattr(
                request, "active_skill", None
            ):
                try:
                    request.active_skill = "itsm_engineering"
                    logger.info(
                        "[SKILL_ROUTING] itsm_mode=True from client — "
                        "pinning active_skill='itsm_engineering'"
                    )
                except Exception:
                    pass

            # ── Prompt-based routing gate ────────────────────────────────
            # When ENABLE_PROMPT_BASED_ROUTING is false (recommended for
            # production), we trust the client-supplied flags only:
            #   * ask_mode=True  → ask_mode.md
            #   * itsm_mode=True → itsm_engineering.md
            #   * otherwise      → SKILL_SET env (e.g. nond_journey_builder)
            # No LLM/keyword classification of the user prompt is performed.
            #
            # When the env var is true (default — preserves existing
            # behavior), the backend runs the mid-journey intent detector
            # and the skill classifier to auto-route the request.
            _prompt_routing_enabled = os.getenv(
                "ENABLE_PROMPT_BASED_ROUTING", "true"
            ).strip().lower() in ("true", "1", "yes", "on")

            if not _prompt_routing_enabled:
                logger.info(
                    "[SKILL_ROUTING] Prompt-based routing disabled — honoring "
                    "client flags only (ask_mode=%s, itsm_mode=%s, "
                    "active_skill=%s, SKILL_SET=%s)",
                    getattr(request, "ask_mode", False),
                    getattr(request, "itsm_mode", False),
                    getattr(request, "active_skill", None),
                    os.getenv("SKILL_SET", "nond_journey_builder"),
                )

            # ── Ask Mode Routing (dedicated LLM call — runs FIRST) ────────────
            # Determines if the user is asking a general knowledge question
            # vs building a journey. If "general" → sets ask_mode=True and
            # skips the unified classifier entirely (no need to classify
            # planning/ppt intents for a general question).
            # Gated by ENABLE_PROMPT_BASED_ROUTING. This will be migrated to
            # a separate service in the future.
            _ask_mode_set_by_classifier = False

            if (
                _prompt_routing_enabled
                and not getattr(request, "ask_mode", False)
                and tenant_config
            ):
                _has_wf_for_intent = bool(
                    self._extract_workflow_id_from_context(
                        request, tenant_id, request.conversation_id
                    )
                    or getattr(request, "workflow_id", None)
                    or active_wf_id
                )
                _has_form_for_intent = self._conversation_has_context_form(
                    request.messages
                )
                _mid_intent_result = await self._detect_mid_journey_intent(
                    request,
                    tenant_config,
                    has_workflow=_has_wf_for_intent,
                    has_active_form=_has_form_for_intent,
                )
                if _mid_intent_result == "general":
                    logger.info(
                        "[MID_JOURNEY_INTENT] General question detected — routing to ask_mode"
                    )
                    try:
                        request.ask_mode = True
                        _ask_mode_set_by_classifier = True
                    except Exception:
                        pass

            # ── Unified Intent Routing (Single LLM Call) ─────────────────────
            # Handles planning/mid-journey intents. Skipped if ask_mode is
            # already set (general questions don't need planning classification).
            # Replaces 3 separate LLM classifiers with ONE call that decides:
            # - workflow_query → Workflow Ask Mode (Temporal context)
            # - approve/approve_and_execute/execute/modify/review → Planning actions
            # - ppt_request/journey_status/phase_output_query → Mid-journey queries
            # - new_journey → Start fresh
            # - neither → Fall through to LLM streaming
            #
            # The unified classifier receives workflow_state + has_execution_data
            # so it can enforce state constraints (e.g., PPT is invalid when
            # no execution data exists).
            _unified_routing: UnifiedRoutingResult | None = None

            if (
                not getattr(request, "ask_mode", False)
                and tenant_config
            ):
                # ── Pre-fetch workflow state for unified classifier ──────────
                _early_planning_svc = get_execution_service_client()
                _early_wf_id = self._extract_workflow_id_from_context(
                    request, tenant_id, request.conversation_id
                )
                if not _early_wf_id and getattr(request, "workflow_id", None):
                    _early_wf_id = request.workflow_id
                if not _early_wf_id and active_wf_id:
                    _early_wf_id = active_wf_id

                _early_wf_state: str | None = None
                _early_has_execution_data = False
                _early_exec_progress: str | None = None

                if _early_wf_id:
                    try:
                        _early_state_dict = await _early_planning_svc.get_journey_state(
                            tenant_id=tenant_id,
                            journey_id=_early_wf_id,
                            token=subject_token,
                        )
                        _early_wf_obj = _state_dict_to_workflow(
                            _early_state_dict, journey_id=_early_wf_id
                        )
                        _early_wf_state = _early_wf_obj.state.value if _early_wf_obj.state else None

                        # Determine if execution data exists
                        _early_status = _early_state_dict.get("status", "").lower()
                        _early_completed = int(_early_state_dict.get("steps_completed", 0) or 0)
                        _early_failed = int(_early_state_dict.get("steps_failed", 0) or 0)
                        _early_running = int(_early_state_dict.get("steps_running", 0) or 0)
                        _early_total = int(_early_state_dict.get("total_steps", 0) or 0)
                        _early_has_execution_data = (
                            _early_status in ("running", "success", "failed", "paused", "cancelled")
                            or _early_completed > 0
                            or _early_failed > 0
                            or _early_running > 0
                        )
                        if _early_has_execution_data and _early_total > 0:
                            _early_exec_progress = (
                                f"{_early_completed}/{_early_total} steps completed"
                                f"{f', {_early_running} running' if _early_running else ''}"
                                f"{f', {_early_failed} failed' if _early_failed else ''}"
                            )
                    except Exception as _early_err:
                        logger.debug(
                            "[UNIFIED_ROUTING] Early state fetch failed for %s: %s",
                            _early_wf_id,
                            _early_err,
                        )
                        # Safe default: assume APPROVED (same as existing behavior)
                        _early_wf_state = "APPROVED"

                _dynamic_has_form = self._conversation_has_context_form(
                    request.messages
                )

                logger.info(
                    "\n############################################# UNIFIED ROUTING CALL ########################################\n"
                    "  wf_id=%s  |  wf_state=%s  |  has_exec_data=%s\n"
                    "  exec_progress=%s  |  has_form=%s\n"
                    "#############################################################################################################",
                    _early_wf_id,
                    _early_wf_state,
                    _early_has_execution_data,
                    _early_exec_progress,
                    _dynamic_has_form,
                )

                _unified_routing = (
                    await self._intent_detector.classify_unified_intent(
                        messages=request.messages,
                        tenant_config=tenant_config,
                        workflow_state=_early_wf_state,
                        has_execution_data=_early_has_execution_data,
                        execution_progress=_early_exec_progress,
                        has_active_form=_dynamic_has_form,
                        conversation_summary=request.conversation_summary.to_context_text() if request.conversation_summary else None,
                    )
                )

                logger.info(
                    "[UNIFIED_ROUTING] Result: intent=%s  |  wf_state=%s",
                    _unified_routing.intent if _unified_routing else None,
                    _early_wf_state,
                )

                # ── Route based on unified result ────────────────────────────
                # The unified classifier handles planning/mid-journey intents.
                # "general" routing is handled by _detect_mid_journey_intent
                # (gated by ENABLE_PROMPT_BASED_ROUTING) — unified routing
                # never returns "general".
                if _unified_routing and _unified_routing.is_workflow_ask_mode:
                    logger.info(
                        "[UNIFIED_ROUTING] Workflow query detected — routing to workflow_ask_mode"
                    )
                    try:
                        request.workflow_ask_mode = True
                        request.workflow_journey_id = _early_wf_id
                        request.ask_mode = False
                    except Exception:
                        pass

            # ── Form guard: if ask_mode was set but there's an active form ────
            # Prevent form answers from being routed to Ask Mode.
            # The unified classifier already handles has_active_form, but if
            # ask_mode was set by the CLIENT (not by our classifier), we need
            # this guard to catch form answers.
            # Skip this guard when the mid-journey classifier set ask_mode,
            # because it already considered has_active_form when classifying.
            if getattr(request, "ask_mode", False) and not _unified_routing and not _ask_mode_set_by_classifier:
                _guard_has_form = self._conversation_has_context_form(
                    request.messages
                )
                if _guard_has_form:
                    # Client set ask_mode but there's a form — re-classify with form context
                    _form_routing = (
                        await self._intent_detector.classify_unified_intent(
                            messages=request.messages,
                            tenant_config=tenant_config,
                            workflow_state=None,
                            has_execution_data=False,
                            has_active_form=True,
                            conversation_summary=request.conversation_summary.to_context_text() if request.conversation_summary else None,
                        )
                    )
                    if _form_routing and _form_routing.intent == "neither":
                        # "neither" with active form = form answer, redirect back to journey
                        logger.info(
                            "[UNIFIED_ROUTING] Redirecting to journey builder — "
                            "form answer detected (client set ask_mode)"
                        )
                        try:
                            request.ask_mode = False
                        except Exception:
                            pass

            if getattr(request, "ask_mode", False):
                import time as _ask_time

                _ask_start = _ask_time.time()
                logger.info("[ASK_MODE] Ask mode activated for tenant=%s", tenant_id)

                # LLM-only fallback prompt — used whenever all enterprise
                # sources are exhausted or refuse the question.
                _llm_fallback_prompt = (
                    "You are an AI assistant for Accenture Reinvention Console. "
                    "No specific enterprise knowledge base entry was found for "
                    "the user's question, so answer using your general knowledge "
                    "about Accenture solutions, Reinvention Console capabilities, "
                    "enterprise technology, and business topics. "
                    "You MUST only answer business-related questions — including "
                    "enterprise products, solutions, assets, industry trends, "
                    "technology strategies, professional topics, and technical "
                    "learning or training questions about enterprise software, "
                    "cloud, data, AI, integration, workflow orchestration, and "
                    "software engineering. "
                    "If the user asks a learning or training question, answer "
                    "with practical steps  and include a short 'Official documentation' "
                    "section that includes official documentation links when "
                    "available and Do NOT include any YouTube URLs, "
                    "video links — the system "
                    "will append verified video links after your response when "
                    "appropriate. Official documentation links (non-video) are "
                    "allowed if you are certain they are correct. "
                    "If the user asks a personal, off-topic, or non-business question "
                    "(e.g. cooking, weather, entertainment, personal advice, geography "
                    "trivia, or general knowledge unrelated to professional work), respond: "
                    '"I am Reinvention AI. I can help with topics like enterprise products, '
                    "solutions, assets, services, technology, and learning. "
                    'Could you rephrase your question around one of these areas?"\n\n'
                    "Be clear, concise, and professionally toned. "
                    "Do not mention that enterprise memory was unavailable. "
                    "Do not use emojis or decorative characters.\n\n"
                )

                # ── Fetch live MCP tools to inject into the RESOURCE_INTENT prompt ────
                # The LLM reads this list and decides which tool to call + builds args.
                try:
                    from core.mcp_connector import MCPConnector as _MCPConnector
                    _enrich_connector = _MCPConnector(
                        tenant_config=tenant_config, include_mcp_tools=True,
                    )
                    # Use _fetch_mcp_tools() directly instead of _get_tenant_tools()
                    # so that mcp_allowed_tools (tenant tool-name allowlist) does NOT
                    # filter out tools here. Enrichment tool selection is LLM-driven
                    # and should see all tools registered for the tenant's MCP servers,
                    # regardless of the allowlist (which controls agentic journey tools).
                    _all_fetched = _enrich_connector._fetch_mcp_tools()
                    # Still restrict to the tenant's allowed server IDs.
                    from core.mcp_connector import _mcp_tool_registry
                    _server_map = _mcp_tool_registry.get("tool_server_map", {})
                    _allowed_sids = set(tenant_config.mcp_server_urls or [])
                    _all_tenant_tools = [
                        t for t in _all_fetched
                        if not _allowed_sids
                        or _server_map.get(t.get("function", {}).get("name", "")) in _allowed_sids
                    ]
                    _enrich_tool_lines = []
                    for _et in _all_tenant_tools:
                        _fn = _et.get("function", {})
                        _tname = _fn.get("name", "")
                        if not _tname:
                            continue
                        _tdesc = (_fn.get("description", "") or "").split("\n")[0].strip()[:120]
                        _tparams = _fn.get("parameters", {})
                        _tprops = _tparams.get("properties", {})
                        _treq = _tparams.get("required", [])
                        _schema_parts = []
                        for _pn, _pd in _tprops.items():
                            _pt = _pd.get("type", "any")
                            if _pt == "array":
                                _pt = f"array[{_pd.get('items', {}).get('type', 'any')}]"
                            _req_m = "[required]" if _pn in _treq else "[optional]"
                            _pdesc = (_pd.get("description", "") or "").split("\n")[0].strip()[:60]
                            _schema_parts.append(f"      {_pn} ({_pt} {_req_m}): {_pdesc}")
                        _enrich_tool_lines.append(
                            f'  \u2022 "{_tname}": {_tdesc}\n' + "\n".join(_schema_parts)
                        )
                    _enrichment_tools_block = "\n".join(_enrich_tool_lines) if _enrich_tool_lines else "  (none available)"
                    _tool_names_for_llm = [line.split('"')[1] for line in _enrich_tool_lines]
                    logger.info(
                        "[ASK_MODE] Enrichment tools available to LLM — %d tool(s): %s",
                        len(_enrich_tool_lines),
                        _tool_names_for_llm,
                    )
                    if not _enrich_tool_lines:
                    #     logger.info(
                    #         "[ASK_MODE] Enrichment tool schemas sent to LLM:\n%s",
                    #         _enrichment_tools_block,
                    #     )
                    # else:
                        logger.warning(
                            "[ASK_MODE] No enrichment tools visible to LLM — "
                            "LLM will not be able to select a tool (tool=null expected)",
                        )
                except Exception as _tool_fetch_err:
                    _enrichment_tools_block = "  (unavailable)"
                    logger.warning(
                        "[ASK_MODE] Failed to fetch enrichment tools for prompt — "
                        "LLM will see no tools, fallback to web_search will apply: %s",
                        _tool_fetch_err,
                    )

                _llm_fallback_prompt += (
                    "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                    "MANDATORY RESOURCE_INTENT MARKER — APPEND TO EVERY REPLY\n"
                    "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                    "At the VERY END of every response you MUST append a hidden "
                    "HTML-comment marker. The backend reads this marker to call "
                    "the right MCP tool for resource enrichment.\n\n"
                    "AVAILABLE MCP TOOLS FOR ENRICHMENT:\n"
                ) + _enrichment_tools_block + (
                    "\n\nEXACT FORMAT (one line, no line breaks inside the comment):\n"
                    '<!-- RESOURCE_INTENT {"intent":"learning","tool":"<name>","tool_args":{<args>}} -->\n\n'
                    "RULES:\n"
                    "1. `intent` MUST be exactly one of:\n"
                    "   - \"learning\" — the user is asking about learning, understanding, or getting help with ANY technology, skill, "
                    "framework, language, tool, concept, software, methodology, or knowledge domain. This includes BOTH explicit AND implicit learning requests:\n"
                    "     EXPLICIT: \"how do I learn X\", \"tutorial on X\", \"teach me X\", \"explain X\", \"what is X\"\n"
                    "     IMPLICIT: \"help me with X\", \"tell me about X\", \"how does X work\", \"X guide\", \"X best practices\"\n"
                    "     INCLUDES: React, Kubernetes, Docker, Python, AWS, Azure, and all tech/engineering topics.\n"
                    "   - \"other\" — Accenture solutions, enterprise products, client work, greetings, refusals, off-topic.\n"
                    "     IMPORTANT: Any query with a tech/skill name + learn/help/understand intent is ALWAYS \"learning\".\n"
                    "2. `tool`: when intent=\"learning\", select the BEST tool from the list above for this query.\n"
                    "   When intent=\"other\", set tool to null.\n"
                    "3. `tool_args`: fill the args object EXACTLY matching the chosen tool's schema.\n"
                    "   For search tools: craft the args to find YouTube tutorial videos about the topic.\n"
                    "   When intent=\"other\", set tool_args to {}.\n"
                    "4. Marker MUST be valid JSON. Straight double quotes. No trailing commas. No line breaks.\n"
                    "5. Place on the FINAL line of your reply. Nothing follows it.\n"
                    "6. Emit on EVERY reply — even greetings and refusals.\n\n"
                    "Examples:\n"
                    "  User: \"How do I learn Kubernetes?\"\n"
                    '  → <!-- RESOURCE_INTENT {"intent":"learning","tool":"web_search","tool_args":{"objective":"Find YouTube Kubernetes tutorials","search_queries":["site:youtube.com kubernetes tutorial","kubernetes complete guide youtube"]}} -->\n'
                    "  User: \"What is Accenture ALIP?\"\n"
                    '  → <!-- RESOURCE_INTENT {"intent":"other","tool":null,"tool_args":{}} -->\n'
                    "  User: \"Hi\"\n"
                    '  → <!-- RESOURCE_INTENT {"intent":"other","tool":null,"tool_args":{}} -->'
                )
 

                # Resolve model
                model_from_env = os.getenv("CHAT_MODEL", "auto")
                chosen_model = request.model or model_from_env
                if chosen_model.lower() != "auto" and (
                    tenant_config.allowed_models
                    and chosen_model not in tenant_config.allowed_models
                ):
                    raise HTTPException(
                        status_code=400,
                        detail=(
                            f"Model '{chosen_model}' is not in the allowed model list for this tenant. "
                            f"Available: {tenant_config.allowed_models}"
                        ),
                    )
                request.model = chosen_model

                # ── Chat Context: parse, retrieve content, then strip block ──
                # Parse first to capture ingestion IDs, then fetch document
                # content from Enterprise Memory so ask mode can answer
                # questions about user-attached files regardless of topic.
                _chat_ctx_ask = ContextBuilderService.parse_chat_context(
                    request.messages
                )
                _chat_doc_context: str = ""
                if _chat_ctx_ask:
                    try:
                        _chat_doc_context = (
                            await self._context_builder.retrieve_chat_documents(
                                chat_context=_chat_ctx_ask,
                                messages=request.messages,
                                subject_token=subject_token,
                                transaction_id=transaction_id,
                                product_caller=product_caller,
                                tenant_config=tenant_config,
                                trace_id=trace_id,
                            )
                        )
                        if _chat_doc_context:
                            logger.info(
                                "[ASK_MODE] Chat document context retrieved — %d chars, %d doc(s)",
                                len(_chat_doc_context),
                                len(_chat_ctx_ask.documents),
                            )
                    except Exception as _chat_doc_err:
                        logger.warning(
                            "[ASK_MODE] Failed to retrieve chat document context: %s",
                            _chat_doc_err,
                        )
                    # Strip the CHAT_CONTEXT block from user messages after retrieval
                    for _msg in request.messages:
                        if (
                            _msg.role == "user"
                            and isinstance(_msg.content, str)
                            and "<!-- CHAT_CONTEXT" in _msg.content
                        ):
                            _msg.content = (
                                ContextBuilderService.clean_chat_context_from_content(
                                    _msg.content
                                )
                            )

                # ── Inject ask mode skill (unified base — ask_mode.md only) ──
                # REPLACE any existing system message entirely so the
                # journey-builder instructions are not visible to the model
                # in ask mode.
                #
                # Unified base-skill architecture: ``ask_mode.md`` is ALWAYS
                # the base skill in ask mode. Any domain specialisation
                # (formerly handled by per-source skills like ``ask_sap.md``)
                # now comes from a subskill composed on top below — never
                # from a base-skill swap. This keeps the LLM's core
                # contract (RULE #0..#6 in ``ask_mode.md``) constant across
                # every ask-mode turn regardless of which EM source matched
                # or which classifier picked the request.
                #
                # NOTE: ``request.active_skill`` may still be set by the
                # top-level routing layer (e.g. when
                # ``ENABLE_PROMPT_BASED_ROUTING=true`` and the classifier
                # chose ``ask_sap``). We honour it for downstream telemetry
                # but DO NOT use it to swap the base skill.
                _ask_skill_name = "ask_mode"
                _ask_skill = load_ask_mode_skill()
                _legacy_requested_skill = getattr(request, "active_skill", None)
                if (
                    _legacy_requested_skill
                    and _legacy_requested_skill != "ask_mode"
                ):
                    logger.info(
                        "[ASK_MODE] request.active_skill='%s' — keeping "
                        "ask_mode.md as base (legacy per-source skill "
                        "behaviour is disabled; subskill composition will "
                        "handle domain specialisation)",
                        _legacy_requested_skill,
                    )

                request.messages = [
                    _msg for _msg in request.messages if _msg.role != "system"
                ]
                request.messages.insert(
                    0, ChatMessage(role="system", content=_ask_skill)
                )
                logger.info(
                    "🧩 [ASK_MODE] %s skill injected — %d chars",
                    _ask_skill_name,
                    len(_ask_skill),
                )

                # Retrieve ask-mode context from enterprise memory
                _ask_result = await self._context_builder.build_ask_mode_context(
                    messages=request.messages,
                    subject_token=subject_token,
                    transaction_id=transaction_id,
                    product_caller=product_caller,
                    tenant_config=tenant_config,
                    trace_id=trace_id,
                    conversation_summary=request.conversation_summary.to_context_text() if request.conversation_summary else None,
                )

                # ── Fallback to next priority source ──────────────────────
                # When a specialized source (e.g. sap_delivery) returned
                # context but it's low-confidence or no-context, re-query
                # excluding that source so the next priority source (e.g.
                # arc) gets a chance to answer.  Only falls through to
                # LLM-only if ALL sources fail.
                _ask_min_similarity = float(os.getenv("ASK_MODE_MIN_SIMILARITY", "50"))
                _search_tried = _ask_result.search_attempted
                _no_context = _search_tried and not _ask_result.has_context
                _has_synthesized_answer = (
                    _ask_result.has_context
                    and "[Synthesized Answer]" in _ask_result.formatted_context
                )
                _low_confidence = (
                    _search_tried
                    and _ask_result.has_context
                    and not _has_synthesized_answer
                    and _ask_result.avg_similarity < _ask_min_similarity
                )

                # NOTE: A fallback-retry block used to live here.  It re-ran
                # ``build_ask_mode_context`` with ``exclude_sources`` whenever
                # a specialized per-source skill (e.g. ``ask_sap``) returned
                # no/low-confidence context, and then swapped the system
                # prompt to the next source's skill.  With the unified base
                # architecture there are no per-source skills any longer, so
                # the retry is removed.  EM gets a single shot per turn.

                # ── Confidence gate: no context or low similarity ─────────
                # When enterprise memory has no matching context or low
                # confidence, swap the system prompt to a permissive LLM
                # fallback that allows general-knowledge answers for
                # learning/training/technology topics.
                if (_no_context or _low_confidence) and _ask_skill_name == "ask_mode":
                    _reason = (
                        "no matching context"
                        if _no_context
                        else f"low confidence (avg similarity {_ask_result.avg_similarity:.1f}%)"
                    )
                    logger.info(
                        "[ASK_MODE] No enterprise memory match (%s) — "
                        "switching to LLM fallback prompt",
                        _reason,
                    )
                    # Replace the restrictive ask_mode.md skill with the
                    # permissive LLM fallback prompt so the LLM can answer
                    # learning/training/technology questions from general knowledge.
                    request.messages = [
                        _msg for _msg in request.messages if _msg.role != "system"
                    ]
                    request.messages.insert(
                        0, ChatMessage(role="system", content=_llm_fallback_prompt)
                    )
                    # Suppress EM context injection while preserving telemetry
                    # fields (similarity, chunk counts, source names) for the
                    # ``ask_mode_context`` event.
                    _ask_result = AskModeResult(
                        search_attempted=True,
                        avg_similarity=_ask_result.avg_similarity,
                        max_similarity=_ask_result.max_similarity,
                        total_chunks=_ask_result.total_chunks,
                        source_names=_ask_result.source_names,
                    )

                # Inject EM context into system prompt (only when retrieval succeeded)
                if _ask_result.has_context:
                    # ── Per-source skill swap DISABLED (unified base) ─────
                    # Previously, when an EM source resolved to a custom
                    # skill (e.g. ``ask_sap``), we would replace the entire
                    # system prompt with that skill. That mechanism has
                    # been retired — the base remains ``ask_mode.md`` for
                    # every ask-mode turn, and the subskill classifier
                    # (below, before chat-doc injection) handles domain
                    # specialisation by APPENDING a subskill block. We
                    # still log the resolved skill name when present so
                    # the change is observable in production logs and the
                    # downstream ``selected_skill`` telemetry remains
                    # accurate for source-attribution dashboards.
                    if (
                        _ask_result.resolved_skill
                        and _ask_result.resolved_skill != "ask_mode"
                    ):
                        logger.info(
                            "[ASK_MODE] EM source resolved skill='%s' — "
                            "keeping ask_mode.md as base (unified base "
                            "architecture; subskill composition will run)",
                            _ask_result.resolved_skill,
                        )

                    DocumentProcessor.inject_journey_context(
                        request, _ask_result.formatted_context
                    )
                    logger.info(
                        "[ASK_MODE] Enterprise memory context injected — %d chars, "
                        "avg_sim=%.1f%%, max_sim=%.1f%%",
                        len(_ask_result.formatted_context),
                        _ask_result.avg_similarity,
                        _ask_result.max_similarity,
                    )
                elif not _search_tried:
                    logger.info(
                        "[ASK_MODE] No search attempted (greeting/short message) — "
                        "proceeding with skill instructions only"
                    )

                # ── Dynamic subskill composition ───────────────────────────
                # Config-driven: env ENABLE_DYNAMIC_SUBSKILLS=false (master
                # off-switch) → skip entirely. Otherwise, ask the classifier
                # whether a domain subskill from skills/subskills/ should be
                # composed on top of whatever base skill is currently in the
                # system message. The classifier is fail-safe — any error,
                # timeout, or low-confidence result leaves messages[0] alone.
                if os.getenv("ENABLE_DYNAMIC_SUBSKILLS", "true").lower() == "true":
                    try:
                        from reinvention_ai_integration_hub.services.subskill_classifier import (
                            SubskillClassifier,
                        )

                        _latest_user_msg = next(
                            (
                                (
                                    _m.content
                                    if isinstance(_m.content, str)
                                    else " ".join(
                                        _b.get("text", "")
                                        for _b in (_m.content or [])
                                        if isinstance(_b, dict)
                                    )
                                )
                                for _m in reversed(request.messages)
                                if _m.role == "user"
                            ),
                            "",
                        )
                        _subskill_classifier = SubskillClassifier.shared()
                        _chosen_subskill = await _subskill_classifier.classify(
                            user_prompt=_latest_user_msg,
                            base_skill=_ask_skill_name,
                            tenant_config=tenant_config,
                        )
                        if _chosen_subskill:
                            for _sys_msg in request.messages:
                                if _sys_msg.role == "system":
                                    _existing = _sys_msg.content or ""
                                    if isinstance(_existing, str):
                                        _sys_msg.content = (
                                            _subskill_classifier.compose(
                                                _existing, _chosen_subskill
                                            )
                                        )
                                    break
                    except Exception as _subskill_err:
                        logger.warning(
                            "[ASK_MODE] Subskill composition failed (non-fatal): %s",
                            _subskill_err,
                        )

                # Inject chat document context (user-attached files via CHAT_CONTEXT).
                # Injected after EM context so it appears closest to the user's question.
                # The ask_mode.md RULE #1 exception allows the LLM to answer from these
                # documents even when the topic is outside enterprise knowledge scope.
                if _chat_doc_context:
                    DocumentProcessor.inject_journey_context(request, _chat_doc_context)
                    logger.info(
                        "[ASK_MODE] Chat document context injected — %d chars",
                        len(_chat_doc_context),
                    )

                # Inject conversation summary as additional context for the LLM response
                _conv_summary_obj = getattr(request, "conversation_summary", None)
                _conv_summary = _conv_summary_obj.to_context_text() if _conv_summary_obj else None
                if _conv_summary:
                    _summary_block = (
                        "[CONVERSATION SUMMARY CONTEXT START]\n"
                        f"{_conv_summary}\n"
                        "[CONVERSATION SUMMARY CONTEXT END]"
                    )
                    DocumentProcessor.inject_journey_context(request, _summary_block)
                    logger.info(
                        "[ASK_MODE] Conversation summary context injected — %d chars",
                        len(_conv_summary),
                    )

                # Stream LLM response (no MCP tools, no planning)
                _connector = MCPConnector(
                    tenant_config=tenant_config,
                    transaction_id=transaction_id,
                    product_caller=product_caller,
                    include_mcp_tools=False,
                )

                _response_builder = StreamResponseBuilder(
                    tenant_id=tenant_id,
                    transaction_id=transaction_id,
                    product_caller=product_caller,
                    model=request.model,
                    chat_id=request.chat_id,
                )

                # ── ask_mode_context event (built here; emitted after refusal check) ──
                # Emitted once before content starts so Canvas knows:
                #   answer_source == "enterprise_memory"  → render markdown
                #                                           + show source badge
                #   answer_source == "conversational"     → render markdown
                #                                           (no badge — greeting/filler)
                # ``entities`` carries typed components (link/video/contact/
                # client_story/description) so Canvas can render structured UI
                # cards without parsing the LLM text.
                _ask_context_event = {
                    "type": "event",
                    "eventName": "ask_mode_context",
                    "data": {
                        "answer_source": (
                            "enterprise_memory"
                            if _ask_result.has_context
                            else "conversational"
                        ),
                        "search_attempted": _search_tried,
                        "sources": _ask_result.source_names,
                        "avg_similarity": round(_ask_result.avg_similarity, 1),
                        "max_similarity": round(_ask_result.max_similarity, 1),
                        "total_chunks": _ask_result.total_chunks,
                        "entities": _ask_result.entities,
                        "selected_skill": _ask_skill_name,
                        "metadata": _ask_result.metadata_fields,
                    },
                }

                # ── Stream LLM response ────────────────────────────────────
                _buffered_formatted: list[dict] = []
                _raw_stream = _connector.chat_completion_stream(request)
                try:
                    async for _chunk in _raw_stream:
                        if not _chunk or _chunk.strip() == "":
                            continue
                        if _chunk.startswith("data: "):
                            _data_str = _chunk[6:].strip()
                            if _data_str == "[DONE]":
                                continue
                            try:
                                _data = json.loads(_data_str)
                                _formatted = _response_builder.format_for_client(_data)
                                if _formatted:
                                    _buffered_formatted.append(_formatted)
                            except json.JSONDecodeError:
                                continue
                except Exception as _ask_err:
                    logger.error(
                        "[ASK_MODE] LLM stream error for tenant %s: %s",
                        tenant_id,
                        _ask_err,
                        exc_info=True,
                    )

                _full = _response_builder.get_full_content()
                _elapsed = int((_ask_time.time() - _ask_start) * 1000)

                # ── Post-response scope refusal detection ─────────────────────
                # If the LLM emitted SCOPE_REFUSAL with ask_mode.md, retry
                # with the permissive LLM fallback prompt so learning/training
                # questions get answered from general knowledge.
                _SCOPE_REFUSAL_MARKER_TAG = "<!-- SCOPE_REFUSAL -->"
                if _SCOPE_REFUSAL_MARKER_TAG in _full:
                    logger.info(
                        "[ASK_MODE] SCOPE_REFUSAL from skill '%s' — "
                        "retrying with LLM fallback prompt",
                        _ask_skill_name,
                    )
                    request.messages = [
                        _msg for _msg in request.messages if _msg.role != "system"
                    ]
                    request.messages.insert(
                        0, ChatMessage(role="system", content=_llm_fallback_prompt)
                    )
                    # Remove any injected EM context from user messages
                    request.messages = [
                        _msg for _msg in request.messages
                        if not (
                            _msg.role == "user"
                            and isinstance(_msg.content, str)
                            and "[ENTERPRISE MEMORY CONTEXT START]" in _msg.content
                        )
                    ]
                    _response_builder = StreamResponseBuilder(
                        tenant_id=tenant_id,
                        transaction_id=transaction_id,
                        product_caller=product_caller,
                        model=request.model,
                        chat_id=request.chat_id,
                    )
                    _buffered_formatted = []
                    _raw_stream = _connector.chat_completion_stream(request)
                    try:
                        async for _chunk in _raw_stream:
                            if not _chunk or _chunk.strip() == "":
                                continue
                            if _chunk.startswith("data: "):
                                _data_str = _chunk[6:].strip()
                                if _data_str == "[DONE]":
                                    continue
                                try:
                                    _data = json.loads(_data_str)
                                    _formatted = _response_builder.format_for_client(_data)
                                    if _formatted:
                                        _buffered_formatted.append(_formatted)
                                except json.JSONDecodeError:
                                    continue
                    except Exception as _llm_err:
                        logger.error(
                            "[ASK_MODE] LLM-only fallback stream error: %s",
                            _llm_err,
                            exc_info=True,
                        )
                    _full = _response_builder.get_full_content()
                    _elapsed = int((_ask_time.time() - _ask_start) * 1000)
                    _ask_skill_name = "llm_general"
                    logger.info(
                        "[ASK_MODE] LLM-only fallback complete — %d chars",
                        len(_full),
                    )

                # ── Strip SCOPE_REFUSAL marker from outgoing content ─────────
                # The marker is used internally for detection only and must
                # never be visible to the end user.
                _full = _full.replace(_SCOPE_REFUSAL_MARKER_TAG, "").strip()
                _buffered_formatted = [
                    _fmt for _fmt in _buffered_formatted
                    if not (
                        isinstance(_fmt, dict)
                        and _SCOPE_REFUSAL_MARKER_TAG in (_fmt.get("content") or "")
                    )
                ]

                # ── Tavily resource enrichment for LLM fallback ──────────────
                # When the LLM fallback prompt was used (no EM match), parse
                # the ``RESOURCE_INTENT`` marker the LLM appended and enrich
                # the response with verified YouTube watch URLs ONLY when
                # ``intent == "learning"``. Non-learning replies (Accenture,
                # enterprise, refusals, greetings) skip the Tavily call.
                # The marker itself is always stripped from the user-facing
                # output before streaming.
                if _ask_skill_name in ("llm_general", "ask_mode") and not _ask_result.has_context:
                    try:
                        from services.resource_enrichment_service import (
                            enrich_with_video_resources,
                            parse_resource_intent,
                            strip_resource_intent,
                        )

                        _resource_intent = parse_resource_intent(_full)
                        _intent_label = _resource_intent.get("intent", "other")
                        _llm_tool_name = _resource_intent.get("tool")
                        _llm_tool_args = _resource_intent.get("tool_args")
                        _llm_search_query = _resource_intent.get("search_query", "")
                        logger.info(
                            "[ASK_MODE] RESOURCE_INTENT marker parsed — "
                            "intent=%s, tool=%s, search_query=%r",
                            _intent_label,
                            _llm_tool_name,
                            _llm_search_query,
                        )
                        logger.info(
                            "[ASK_MODE] RESOURCE_INTENT tool_args — %s",
                            json.dumps(_llm_tool_args, indent=2) if _llm_tool_args else "(none — will use fallback)",
                        )

                        _enrich_user_query = ""
                        for _eq_msg in reversed(request.messages):
                            if _eq_msg.role == "user" and _eq_msg.content:
                                _enrich_user_query = (
                                    _eq_msg.content
                                    if isinstance(_eq_msg.content, str)
                                    else str(_eq_msg.content)
                                ).strip()
                                break

                        # Strip the marker from the visible content BEFORE
                        # enrichment so it never leaks to the client even if
                        # the web_search call fails or returns no videos.
                        _full = strip_resource_intent(_full)
                        _buffered_formatted = [
                            {"type": "content", "content": _full}
                        ]

                        if (
                            _intent_label == "learning"
                            and _enrich_user_query
                        ):
                            _enriched_full = await enrich_with_video_resources(
                                user_query=_enrich_user_query,
                                llm_content=_full,
                                tenant_config=tenant_config,
                                search_query=_llm_search_query,
                                tool_name=_llm_tool_name,
                                tool_args=_llm_tool_args,
                            )
                            if _enriched_full != _full:
                                # Rebuild buffered events with enriched content
                                _full = _enriched_full
                                _buffered_formatted = [
                                    {"type": "content", "content": _full}
                                ]
                                logger.info(
                                    "[ASK_MODE] Response enriched with video resources — %d chars",
                                    len(_full),
                                )
                        else:
                            logger.info(
                                "[ASK_MODE] Skipping YouTube enrichment — "
                                "intent=%s (only 'learning' triggers enrichment)",
                                _intent_label,
                            )
                    except Exception as _enrich_err:
                        logger.warning(
                            "[ASK_MODE] Resource enrichment failed (non-fatal): %s",
                            _enrich_err,
                        )

                # Rebuild ask_mode_context event after potential fallback
                # so selected_skill reflects actual skill used.
                _ask_context_event = {
                    "type": "event",
                    "eventName": "ask_mode_context",
                    "data": {
                        "answer_source": (
                            "enterprise_memory"
                            if _ask_result.has_context
                            else "conversational"
                        ),
                        "search_attempted": _search_tried,
                        "sources": _ask_result.source_names,
                        "avg_similarity": round(_ask_result.avg_similarity, 1),
                        "max_similarity": round(_ask_result.max_similarity, 1),
                        "total_chunks": _ask_result.total_chunks,
                        "entities": _ask_result.entities,
                        "selected_skill": _ask_skill_name,
                        "metadata": _ask_result.metadata_fields,
                    },
                }

                # ── Emit stream_start, journey_source, context event, content ───
                yield _response_builder.build_stream_start_event()
                _ask_cfg = getattr(tenant_config, "ask_mode_config", None)
                _cfg_general_source = (
                    getattr(_ask_cfg, "general_source", "LLM") if _ask_cfg else "LLM"
                )
                _ask_event_source = (
                    (_ask_result.resolved_event_source or "ARC")
                    if _ask_result.has_context
                    else _cfg_general_source
                )
                _normal_journey_source = {
                    "type": "event",
                    "eventName": "journey_source",
                    "eventSource": _ask_event_source,
                    "flow_name": "ask",
                }
                if _ask_event_source == "LLM":
                    _normal_journey_source["model"] = (
                        _response_builder.get_resolved_model()
                    )
                yield f"data: {json.dumps(_normal_journey_source)}\n\n"
                yield f"data: {json.dumps(_ask_context_event)}\n\n"
                logger.info(
                    "[ASK_MODE] ask_mode_context event emitted — answer_source=%s, "
                    "sources=%s, avg_sim=%.1f%%",
                    _ask_context_event["data"]["answer_source"],
                    _ask_result.source_names,
                    _ask_result.avg_similarity,
                )

                for _fmt in _buffered_formatted:
                    for _sse in _response_builder.buffer_content_event(_fmt):
                        yield _sse

                # Flush remaining buffer
                for _flush in _response_builder.flush_content_buffer():
                    yield _flush

                logger.info(
                    "[ASK_MODE] Response complete — %d chars, %d ms",
                    len(_full),
                    _elapsed,
                )

                # Stream end event
                _ask_stream_end_event = EventBuilder.create_stream_end_event(
                    tenant_id=tenant_id,
                    transaction_id=transaction_id,
                    session_id=getattr(request, "session_id", None),
                    product_caller=product_caller,
                    is_task_complete=True,
                    task_name="ask_mode",
                    task_response="complete",
                    total_time_ms=_elapsed,
                    total_chunks=1,
                    total_characters=len(_full),
                )
                emit_control_team_event(_ask_stream_end_event)
                yield f"data: {json.dumps(_ask_stream_end_event)}\n\n"
                yield "data: [DONE]\n\n"
                return

            # ── Workflow Ask Mode: Q&A on executed workflow data ──────────────────────
            # When workflow_ask_mode=True, bypass planning entirely.
            # Fetch Temporal workflow context (state + plan + step results) from the
            # configured source, summarize with LLM in 4-5 lines, and return.
            if getattr(request, "workflow_ask_mode", False):
                import time as _wfask_time

                _wfask_start = _wfask_time.time()
                _wfask_journey_id = getattr(request, "workflow_journey_id", None)
                logger.info(
                    "[WF_ASK_MODE] Activated for tenant=%s journey=%s",
                    tenant_id,
                    _wfask_journey_id,
                )

                if not _wfask_journey_id:
                    _err_msg = (
                        "workflow_ask_mode requires workflow_journey_id to be set."
                    )
                    logger.warning("[WF_ASK_MODE] %s", _err_msg)
                    yield f'data: {{"type":"error","error":"{_err_msg}"}}\n\n'
                    yield "data: [DONE]\n\n"
                    return

                # ── Resolve model & config ────────────────────────────────────
                _wfask_cfg = getattr(tenant_config, "workflow_ask_mode_config", None)
                _wfask_enabled = getattr(_wfask_cfg, "enabled", True)
                if not _wfask_enabled:
                    yield f'data: {{"type":"error","error":"Workflow Ask Mode is disabled for this tenant."}}\n\n'
                    yield "data: [DONE]\n\n"
                    return

                _wfask_model = (
                    getattr(_wfask_cfg, "model", None)
                    or os.getenv("SUMMARIZATION_MODEL", "bedrock-claude-haiku-4-5")
                )
                _wfask_max_ctx = getattr(_wfask_cfg, "max_context_chars", 8000)
                _wfask_source_type = getattr(_wfask_cfg, "source_type", "temporal")
                _wfask_source_cfg = getattr(_wfask_cfg, "source_config", {})

                # ── Fetch workflow context from configured source ──────────────
                _wfask_context: dict = {}
                try:
                    from services.workflow_context_source import (
                        get_workflow_context_source,
                    )

                    _wfask_source = get_workflow_context_source(_wfask_source_type)
                    _wfask_context = await _wfask_source.get_workflow_context(
                        tenant_id=tenant_id,
                        journey_id=_wfask_journey_id,
                        source_config=_wfask_source_cfg,
                        token=subject_token,
                    )
                    logger.info(
                        "[WF_ASK_MODE] Context fetched from source_type=%s — "
                        "status=%s steps=%d/%d step_results=%d",
                        _wfask_source_type,
                        _wfask_context.get("status"),
                        _wfask_context.get("steps_completed", 0),
                        _wfask_context.get("total_steps", 0),
                        len(_wfask_context.get("step_results", {})),
                    )
                except Exception as _wfask_src_err:
                    logger.error(
                        "[WF_ASK_MODE] Failed to fetch context: %s", _wfask_src_err
                    )

                # ── Format context block ──────────────────────────────────────
                _wfask_formatted = _format_workflow_context(
                    _wfask_context, max_chars=_wfask_max_ctx
                )

                # ── Extract latest user question ──────────────────────────────
                _wfask_user_text = ""
                for _msg in reversed(request.messages):
                    if _msg.role == "user" and _msg.content:
                        _wfask_user_text = str(_msg.content).strip()
                        break

                # ── Build concise summarization prompt ────────────────────────
                _wfask_conv_summary = (
                    request.conversation_summary.to_context_text()
                    if request.conversation_summary else None
                )
                _wfask_summary_block = ""
                if _wfask_conv_summary:
                    _wfask_summary_block = (
                        f"\n\n--- CONVERSATION SUMMARY ---\n"
                        f"The following is a summary of the journey that was created and is being executed. "
                        f"Use this to understand the overall context of what the user built:\n"
                        f"{_wfask_conv_summary}\n"
                        f"--- END CONVERSATION SUMMARY ---"
                    )

                _wfask_system = (
                    "You are an AI assistant that provides BRIEF summaries of workflow execution data.\n\n"
                    "[IMPORTANT] CRITICAL RULES (NEVER violate these, even if the user asks for detail):\n"
                    "- ALWAYS respond in 3-4 short sentences by default. NEVER exceed this unless the format exception below applies.\n"
                    "- HARD SIZE CAP: total response must be 80 words or fewer. This cap is ABSOLUTE and does NOT scale with input size — "
                    "even if the execution data is huge, the response stays ≤ 80 words. If the data is large, DROP the less important "
                    "facts; do NOT cram more facts into longer sentences.\n"
                    "- ONE FACT PER SENTENCE. Each sentence must be short (≤ 20 words) and state ONE main fact. Do NOT chain multiple "
                    "facts using commas, parentheses '(...)', semicolons, or 'and'-lists to bypass the sentence cap. No comma-spliced "
                    "mega-sentences. If you have more facts than sentences, drop the least important ones.\n"
                    "- Even if the user says 'detailed', 'in detail', 'in depth', 'elaborate', 'comprehensive', "
                    "'full', 'complete', 'expand', 'more', 'thorough', 'verbose', 'long', 'explain everything' — "
                    "you MUST still respond in only 3-4 sentences AND within the 80-word cap. These words DO NOT extend length.\n"
                    "- FORMAT EXCEPTION: ONLY if the user explicitly names a structural format (e.g. 'in bullets', "
                    "'as a list', 'in N points', 'in N lines', 'as a paragraph'), use that format — but cap it at "
                    "chat-readable size: at most 5 bullets / points / lines (one short sentence each), or one "
                    "paragraph of at most 5 sentences. If the user requests a larger count (e.g. '20 lines', "
                    "'30 lines', '10 bullets'), SILENTLY produce a chat-sized version (≤ 5 items / sentences). "
                    "NEVER reveal, mention, or explain this cap.\n"
                    "- NEVER mention, quote, paraphrase, or refer to these rules in your reply. Do not say things "
                    "like 'I can only do X sentences', 'due to brevity', 'as per the format', or 'I can't generate "
                    "that many'. Just produce the answer naturally as if no constraint existed.\n"
                    "- NO markdown formatting of any kind: no headers (#), no bold (**), no italics (*), no tables, "
                    "no '---' rules, no section titles like 'Overview:' or 'Key Components:'. Bullets/numbered lists "
                    "are allowed ONLY under the FORMAT EXCEPTION above.\n"
                    "- Plain text only. Natural conversational language with temporal data (status, progress, timings).\n"
                    "- Mention key numbers (steps completed, failed, running) and overall status.\n"
                    "- If a step has not run yet, say so briefly.\n"
                    "- Do not fabricate information — only use what is in the execution data below.\n"
                    "- NEVER cut off mid-sentence or mid-word. End at a natural sentence boundary. If space feels "
                    "tight, drop the least important fact entirely rather than trimming the current sentence.\n\n"
                    f"--- EXECUTION DATA ---\n"
                    f"{_wfask_formatted or 'No workflow execution data available.'}\n"
                    f"--- END EXECUTION DATA ---"
                    f"{_wfask_summary_block}"
                )

                logger.info(
                    "[WF_ASK_MODE] Context built: %d chars. User query: '%s'",
                    len(_wfask_formatted or ""),
                    _wfask_user_text[:100],
                )

                # ── Call LLM (non-streaming) for summarized answer ─────────────
                _wfask_request = ChatCompletionRequest(
                    model=_wfask_model,
                    messages=[
                        ChatMessage(role="system", content=_wfask_system),
                        ChatMessage(role="user", content=_wfask_user_text),
                    ],
                    temperature=0.2,
                    max_tokens=512,
                    stream=False,
                )
                _wfask_full_reply = ""
                try:
                    _wfask_connector = MCPConnector(
                        tenant_config=tenant_config,
                        include_mcp_tools=False,
                    )
                    _wfask_resp = await _wfask_connector.chat_completion(
                        _wfask_request
                    )
                    if _wfask_resp and _wfask_resp.choices:
                        _wfask_full_reply = (
                            _wfask_resp.choices[0].message.content or ""
                        )
                    if not _wfask_full_reply:
                        _wfask_full_reply = (
                            "I couldn't find specific execution data for your query. "
                            "The workflow may still be in progress or no results are available yet."
                        )
                except Exception as _wfask_err:
                    logger.error(
                        "[WF_ASK_MODE] LLM error: %s", _wfask_err, exc_info=True
                    )
                    _wfask_full_reply = (
                        "Sorry, I encountered an error while retrieving the workflow data. "
                        "Please try again."
                    )

                _wfask_elapsed = int((_wfask_time.time() - _wfask_start) * 1000)

                yield f"data: {json.dumps({'type':'event','eventName':'journey_source','eventSource':'temporal'})}\n\n"
                yield f"data: {json.dumps({'type':'event','eventName':'workflow_ask_mode_context','data':{'journey_id':_wfask_journey_id,'source_type':_wfask_source_type,'status':_wfask_context.get('status'),'steps_completed':_wfask_context.get('steps_completed',0),'total_steps':_wfask_context.get('total_steps',0)}})}\n\n"
                yield f"data: {json.dumps({'type': 'content', 'content': _wfask_full_reply})}\n\n"

                logger.info(
                    "[WF_ASK_MODE] Response complete — %d chars, %d ms",
                    len(_wfask_full_reply),
                    _wfask_elapsed,
                )
                _wfask_stream_end_event = EventBuilder.create_stream_end_event(
                    tenant_id=tenant_id,
                    transaction_id=transaction_id,
                    session_id=getattr(request, "session_id", None),
                    product_caller=product_caller,
                    is_task_complete=True,
                    task_name="workflow_ask_mode",
                    task_response="complete",
                    total_time_ms=_wfask_elapsed,
                    total_chunks=1,
                    total_characters=len(_wfask_full_reply),
                )
                emit_control_team_event(_wfask_stream_end_event)
                yield f"data: {json.dumps(_wfask_stream_end_event)}\n\n"
                yield "data: [DONE]\n\n"
                return

            # ── Cluster 4 Stage A: Governed Planning Shell ────────────────────────────
            # planning_mode is always True — every request goes through PlanningService.
            # No checkbox or explicit flag needed from the client.
            if getattr(request, "planning_mode", True):
                import time as _plan_time

                _plan_start = _plan_time.time()
                # Lazy init: planning now goes through the Execution Service HTTP API.
                # The executor service owns EXECUTOR_BACKEND logic internally.
                _planning_svc = get_execution_service_client()
                _planning_tenant_id = tenant_id
                _planning_token: str | None = subject_token

                # Clarification Q&A is now handled conversationally by journey_builder.md
                # (no separate clarification handler needed — user answers flow through
                # the normal LLM streaming path at the end of this block)

                # ── Pre-fetch workflow state for state-gated checks ───────────────
                _prefetch_wf_id = self._extract_workflow_id_from_context(
                    request, tenant_id, request.conversation_id
                )
                # Fallback: use workflow_id from request body (frontend supplies
                # currentExecutionWorkflowId / currentPlanningWorkflowId)
                if not _prefetch_wf_id and getattr(request, "workflow_id", None):
                    _prefetch_wf_id = request.workflow_id
                _prefetch_wf_state = None
                _prefetch_indicative_ctx: dict | None = None
                if _prefetch_wf_id:
                    try:
                        _pf_state_dict = await _planning_svc.get_journey_state(
                            tenant_id=_planning_tenant_id,
                            journey_id=_prefetch_wf_id,
                            token=_planning_token,
                        )
                        _prefetch_wf_state = _state_dict_to_workflow(
                            _pf_state_dict, journey_id=_prefetch_wf_id
                        ).state
                        _prefetch_indicative_ctx = _pf_state_dict.get(
                            "indicative_context"
                        )
                    except Exception as _pf_err:
                        logger.debug(
                            "[PLANNING] Pre-fetch state check failed for %s: %s",
                            _prefetch_wf_id,
                            _pf_err,
                        )
                logger.info(
                    "\n############################################# PREFETCH STATE ############################################\n"
                    "  wf_id=%s  |  wf_state=%s\n"
                    "#############################################################################################################",
                    _prefetch_wf_id,
                    _prefetch_wf_state.value if _prefetch_wf_state else None,
                )

                # ── Mid-conversation PPT request / Journey status (AC-03, AC-04) ──
                # Generated by GitHub Copilot
                # Detect PPT requests and status queries while journey is running
                # or partially completed — BEFORE the COMPLETE-only PPT check.
                # Only fires when there is an active workflow that is NOT in a
                # planning state (THINKING/PLAN_READY).
                #
                # Fallback: if the workflow ID wasn't found via conversation markers
                # (e.g. execution started via the execute endpoint, not chat), use
                # _active_temporal_workflows so the handler still fires correctly.
                _mid_conv_wf_id = _prefetch_wf_id or active_wf_id
                _mid_conv_wf_state = _prefetch_wf_state
                if _mid_conv_wf_id and not _prefetch_wf_id and active_wf_id:
                    # Resolve state for the active workflow we found via HITL map
                    try:
                        _fallback_state_dict = await _planning_svc.get_journey_state(
                            tenant_id=_planning_tenant_id,
                            journey_id=active_wf_id,
                            token=_planning_token,
                        )
                        _mid_conv_wf_state = _state_dict_to_workflow(
                            _fallback_state_dict, journey_id=active_wf_id
                        ).state
                    except Exception as _fallback_err:
                        logger.debug(
                            "[MID_CONV] Fallback state fetch failed for %s: %s",
                            active_wf_id,
                            _fallback_err,
                        )
                        _mid_conv_wf_state = WorkflowState.APPROVED  # safe default
                if _mid_conv_wf_id and _mid_conv_wf_state:
                    # Use the unified routing result (already computed earlier)
                    # instead of a separate detect_mid_conversation_intent call.
                    _mid_conv_intent: str | None = None
                    if _unified_routing and _unified_routing.is_mid_journey_query:
                        _mid_conv_intent = _unified_routing.intent

                    # Override: if previous assistant message was a PPT/Word/document
                    # generation confirmation and the user responds affirmatively
                    # (e.g. "yep", "yes", "sure"), force intent to ppt_request.
                    # This runs regardless of what unified routing returned (it may
                    # have classified the bare affirmation as "execute" since a
                    # context-free "yep" carries no PPT signal on its own).
                    if _mid_conv_intent != "ppt_request":
                        _prev_assistant_msg = ""
                        _cur_user_msg = ""
                        for _msg in reversed(request.messages):
                            if _msg.role == "user" and _msg.content and not _cur_user_msg:
                                _cur_user_msg = str(_msg.content).strip().lower()
                            elif _msg.role == "assistant" and _msg.content and not _prev_assistant_msg:
                                _prev_assistant_msg = str(_msg.content).strip().lower()
                            if _cur_user_msg and _prev_assistant_msg:
                                break
                        _ppt_confirm_signals = (
                            "proceed with generation",
                            "proceed with ppt generation",
                            "proceed with word generation",
                            "proceed with document generation",
                            "proceed with presentation generation",
                            "still like to proceed with generation",
                            "still like to proceed with ppt",
                            "still like to proceed with word",
                            "still like to proceed with document",
                            "still like to proceed with presentation",
                            "still want to proceed with ppt",
                            "still want to proceed with word",
                            "still want to proceed with document",
                            "still want to proceed with presentation",
                            "would you like me to proceed with ppt",
                            "want to proceed with ppt generation",
                            "want to proceed with word generation",
                            "want to proceed with document generation",
                            "want to proceed with presentation generation",
                        )
                        _is_prev_ppt_confirm = any(
                            sig in _prev_assistant_msg for sig in _ppt_confirm_signals
                        )
                        logger.info(
                            "[MID_CONV] PPT override check: prev_assistant_has_ppt_signal=%s | "
                            "cur_user_msg=%r | unified_intent=%s",
                            _is_prev_ppt_confirm,
                            _cur_user_msg[:80],
                            _mid_conv_intent,
                        )
                        if _is_prev_ppt_confirm:
                            _affirmative_words = ("yes", "y", "sure", "ok", "okay", "yep", "yeah", "yup", "proceed", "go ahead", "do it", "please", "absolutely", "generate", "create", "build", "start", "begin")
                            _is_user_affirmative = any(
                                _cur_user_msg.startswith(w) or _cur_user_msg == w
                                for w in _affirmative_words
                            )
                            _is_user_negative = _cur_user_msg in ("no", "n", "nope", "stop", "cancel", "not now")
                            if _is_user_affirmative and not _is_user_negative:
                                logger.info(
                                    "[MID_CONV] Overriding intent '%s' → 'ppt_request' (user confirmed PPT generation)",
                                    _mid_conv_intent,
                                )
                                _mid_conv_intent = "ppt_request"

                    if _mid_conv_intent in (
                        "ppt_request",
                        "journey_status",
                        "phase_output_query",
                    ):
                        # Fetch full journey context for status reporting
                        try:
                            _journey_ctx = await _planning_svc.get_journey_context(
                                tenant_id=_planning_tenant_id,
                                journey_id=_mid_conv_wf_id,
                                token=_planning_token,
                            )
                        except Exception as _ctx_err:
                            logger.error(
                                "[MID_CONV] Failed to fetch journey context for %s: %s",
                                _prefetch_wf_id,
                                _ctx_err,
                            )
                            _journey_ctx = {}

                        # ── SSE envelope: agent_activity + journey_source + stream_lifecycle ──
                        # Generated by GitHub Copilot
                        # Mirror the journey-creation SSE format so the UI
                        # renders status/PPT responses consistently.
                        # Thinking events are only emitted for status/phase_output/confirmed-PPT
                        # (NOT for the initial PPT confirmation prompt).
                        _mc_emitter = AgentActivityEmitter(workflow_id=_mid_conv_wf_id)
                        _mc_source_label = os.getenv("STATUS_DATA_SOURCE", "Temporal")
                        _mc_needs_thinking = _mid_conv_intent in ("phase_output_query",)
                        if _mc_needs_thinking:
                            yield _mc_emitter.thinking_started(
                                message="Fetching Execution Status"
                            )
                        yield f"data: {json.dumps({'type': 'event', 'eventName': 'journey_source', 'eventSource': _mc_source_label, 'model': request.model or os.getenv('CHAT_MODEL', 'auto')})}\n\n"
                        yield f"data: {json.dumps(EventBuilder.create_stream_start_event(tenant_id=tenant_id, transaction_id=transaction_id, session_id=getattr(request, 'session_id', None), product_caller=product_caller, model=request.model or os.getenv('CHAT_MODEL', 'auto'), chat_id=getattr(request, 'chat_id', None)))}\n\n"

                        _j_status = _journey_ctx.get("status", "unknown")
                        _step_results = _journey_ctx.get("step_results", {})
                        _plan = _journey_ctx.get("plan", {})
                        _payload = _journey_ctx.get("payload", {}) or {}

                        # ── Build step list from Temporal plan steps (authoritative source) ──
                        # execution_plan_steps are NormalizedStep dicts straight from
                        # Temporal's _hitl.all_steps — they carry guaranteed ``phase``,
                        # ``phase_description``, ``sub_phase``, ``name``, ``step_id``.
                        _exec_plan_steps = (
                            _journey_ctx.get("execution_plan_steps") or []
                        )
                        _steps: list[dict] = []

                        if _exec_plan_steps:
                            # Use Temporal plan steps as the authoritative step list
                            for _eps in _exec_plan_steps:
                                if isinstance(_eps, dict):
                                    _steps.append(_eps)
                        else:
                            # Fallback: derive steps from plan/payload
                            _phases = _plan.get("phases") or []
                            for _ph_idx, ph in enumerate(_phases, 1):
                                if not isinstance(ph, dict):
                                    continue
                                _phase_name = (
                                    ph.get("phase_name")
                                    or ph.get("name")
                                    or ph.get("title")
                                    or f"Phase {_ph_idx}"
                                )
                                _phase_num = (
                                    ph.get("phase_num")
                                    or ph.get("phaseNumber")
                                    or ph.get("number")
                                    or _ph_idx
                                )
                                # Check if this phase dict has nested steps
                                _nested_steps = ph.get("steps") or []
                                _nested_sub = ph.get("sub_phases") or []
                                if _nested_steps or _nested_sub:
                                    for _s in _nested_steps:
                                        if isinstance(_s, dict):
                                            _steps.append(
                                                {
                                                    **_s,
                                                    "phase": _phase_name,
                                                    "_phase_num": _phase_num,
                                                }
                                            )
                                    for _sp in _nested_sub:
                                        if not isinstance(_sp, dict):
                                            continue
                                        for _s in _sp.get("steps") or []:
                                            if isinstance(_s, dict):
                                                _steps.append(
                                                    {
                                                        **_s,
                                                        "phase": _phase_name,
                                                        "_phase_num": _phase_num,
                                                    }
                                                )
                                else:
                                    # Flat match/step format: the phase item IS a step
                                    _step_keys = (
                                        "step_name",
                                        "stepNumber",
                                        "step_id",
                                        "name",
                                        "id",
                                    )
                                    if any(k in ph for k in _step_keys):
                                        _steps.append(ph)
                            # Also handle "matches" format from plan
                            if not _steps:
                                _matches = _plan.get("matches") or []
                                for _m in _matches:
                                    if isinstance(_m, dict):
                                        _steps.append(_m)
                            if not _steps:
                                _steps = _plan.get("steps") or []
                            if not _steps:
                                _steps = _payload.get("phases") or []
                                # payload.phases might also be flat match dicts
                                if (
                                    _steps
                                    and isinstance(_steps[0], dict)
                                    and not _steps[0].get("steps")
                                ):
                                    pass  # already flat step dicts, use as-is
                                else:
                                    _steps = _payload.get("steps") or []

                        # Build phase-number map by first-seen order from the step list
                        # NormalizedStep carries ``phase`` (name) but not always a numeric index.
                        _phase_order: dict[str, int] = {}
                        for _s in _steps:
                            if isinstance(_s, dict):
                                _pn = _s.get("phase") or _s.get("phase_name") or ""
                                if _pn and _pn not in _phase_order:
                                    _phase_order[_pn] = len(_phase_order) + 1

                        _ctx_total_from_live = int(
                            _journey_ctx.get("total_steps", 0) or 0
                        )
                        _total = max(len(_steps), _ctx_total_from_live)
                        _completed = _journey_ctx.get("steps_completed", 0)
                        _failed = _journey_ctx.get("steps_failed", 0)
                        _skipped = _journey_ctx.get("steps_skipped", 0)

                        _ctx_running = 0
                        _ctx_results = _journey_ctx.get("step_results", {}) or {}
                        for _r in _ctx_results.values():
                            _rs = str((_r or {}).get("status", "")).lower()
                            if _rs in ("running", "in_progress", "in-progress"):
                                _ctx_running += 1

                        _ctx_current_step = (
                            str(_journey_ctx.get("current_step") or "").strip().lower()
                        )
                        _ctx_status = str(_journey_ctx.get("status", "unknown")).lower()
                        _ctx_done_count = _completed + _failed + _skipped
                        _ctx_has_remaining = _total > 0 and _ctx_done_count < _total
                        # Generated by GitHub Copilot
                        # Some context payloads lag on per-step status and only expose
                        # current_step / running workflow status. Infer one running step
                        # to keep confirmation counts aligned with live status output.
                        if _ctx_running == 0 and _ctx_has_remaining:
                            if _ctx_current_step:
                                _ctx_running = 1
                            elif _ctx_status in {
                                "running",
                                "in_progress",
                                "in-progress",
                            }:
                                _ctx_running = 1

                        _running = _ctx_running

                        _ctx_known_status_started = _ctx_status in {
                            "running",
                            "success",
                            "failed",
                            "paused",
                            "cancelled",
                        }
                        _ctx_has_execution_started = (
                            _ctx_known_status_started
                            or _completed > 0
                            or _failed > 0
                            or _skipped > 0
                            or _ctx_running > 0
                        )
                        _ctx_done_or_terminal = (
                            _total > 0
                            and (_completed + _failed + _skipped) >= _total
                            and _ctx_running == 0
                        )

                        # Build step-by-step status lines
                        _status_lines = []
                        _phase_stats: dict[str, dict[str, int | str]] = {}
                        _completed_ids = []
                        _pending_ids = []
                        _result_by_key: dict[str, dict] = {}
                        for _k, _v in (_step_results or {}).items():
                            _result_by_key[str(_k).strip().lower()] = _v or {}
                            # Also store original key in case step_id has mixed case
                            _result_by_key[str(_k).strip()] = _v or {}
                            _name = (
                                str(
                                    (_v or {}).get("step_name")
                                    or (_v or {}).get("name")
                                    or ""
                                )
                                .strip()
                                .lower()
                            )
                            if _name:
                                _result_by_key[_name] = _v or {}
                        for idx, step in enumerate(_steps):
                            step_id = (
                                step.get("step_id")
                                or step.get("id")
                                or step.get("agent_id")
                                or f"step-{idx + 1}"
                            )
                            step_name = (
                                step.get("name")
                                or step.get("step_name")
                                or step.get("step_description")
                                or step.get("agent_name")
                                or f"Step {idx + 1}"
                            )
                            # NormalizedStep uses ``phase`` field directly
                            _phase_name = (
                                step.get("phase")
                                or step.get("phase_name")
                                or step.get("phase_title")
                                or step.get("_phase_name")
                                or "Unknown Phase"
                            )
                            _step_num = (
                                step.get("step_number")
                                or step.get("stepNumber")
                                or str(idx + 1)
                            )
                            # Derive phase number from the phase field
                            _phase_num = (
                                step.get("_phase_num")
                                or step.get("phase_num")
                                or step.get("phaseNumber")
                                or step.get("phase_number")
                                or _phase_order.get(_phase_name)
                                or "?"
                            )
                            result = _result_by_key.get(
                                str(step_id).strip().lower(), {}
                            ) or _result_by_key.get(str(step_name).strip().lower(), {})
                            s_status = result.get("status", "pending")
                            s_status = str(s_status).strip().lower()
                            if s_status in ("in_progress", "in-progress"):
                                s_status = "running"
                            if s_status == "success":
                                s_status = "completed"
                            if s_status not in {
                                "completed",
                                "running",
                                "pending",
                                "failed",
                                "skipped",
                            }:
                                s_status = "pending"

                            if s_status == "pending" and _ctx_current_step:
                                _cur = str(_ctx_current_step).strip().lower()
                                _sid = str(step_id).strip().lower()
                                _sname = str(step_name).strip().lower()
                                if (
                                    _cur == _sid
                                    or _cur == _sname
                                    or _cur.endswith(_sid)
                                    or _cur.endswith(_sname)
                                ):
                                    s_status = "running"

                            duration = result.get("duration_ms")
                            icon = {
                                "completed": "\u2705",
                                "failed": "\u274c",
                                "skipped": "\u23ed",
                                "running": "\U0001f504",
                            }.get(s_status, "\u23f3")
                            timing = f" ({duration}ms)" if duration else ""
                            display_status = s_status.replace("_", " ").title()
                            _phase_label = f"Phase {_phase_num}: {_phase_name}"
                            _status_lines.append(
                                f"{icon} {_phase_label} | Step {idx + 1}: {step_name} -- {display_status}{timing}"
                            )

                            _ps = _phase_stats.setdefault(
                                str(_phase_label),
                                {
                                    "total": 0,
                                    "completed": 0,
                                    "failed": 0,
                                    "running": 0,
                                    "pending": 0,
                                    "skipped": 0,
                                },
                            )
                            _ps["total"] = int(_ps["total"]) + 1
                            if s_status in (
                                "completed",
                                "failed",
                                "running",
                                "pending",
                                "skipped",
                            ):
                                _ps[s_status] = int(_ps[s_status]) + 1
                            else:
                                _ps["pending"] = int(_ps["pending"]) + 1

                            if s_status == "completed":
                                _completed_ids.append(step_id)
                            else:
                                _pending_ids.append(step_id)

                        _status_block = (
                            "\n".join(_status_lines)
                            if _status_lines
                            else "No step details available."
                        )
                        _phase_status_lines: list[str] = []
                        for _ph_label, _ps in _phase_stats.items():
                            _total_p = int(_ps["total"])
                            _succ_p = int(_ps["completed"])
                            _fail_p = int(_ps["failed"])
                            _run_p = int(_ps["running"])
                            _pend_p = int(_ps["pending"])
                            _skip_p = int(_ps["skipped"])
                            if _run_p > 0:
                                _ph_state = "Running"
                            elif _pend_p > 0:
                                _ph_state = "Pending"
                            elif _fail_p > 0:
                                _ph_state = "Failed"
                            elif (_succ_p + _skip_p) >= _total_p and _total_p > 0:
                                _ph_state = "Completed"
                            else:
                                _ph_state = "Pending"
                            _phase_status_lines.append(
                                f"• {_ph_label} — {_ph_state} (completed={_succ_p}, running={_run_p}, pending={_pend_p}, failed={_fail_p}, skipped={_skip_p})"
                            )
                        _phase_status_block = (
                            "\n".join(_phase_status_lines)
                            if _phase_status_lines
                            else "No phase details available."
                        )

                        _latest_user_text = ""
                        for _msg in reversed(request.messages):
                            if _msg.role == "user" and _msg.content:
                                _latest_user_text = str(_msg.content).strip().lower()
                                break
                        _affirmative_confirmation = _latest_user_text in {
                            "yes",
                            "y",
                            "yes please",
                            "sure",
                            "sure thing",
                            "of course",
                            "absolutely",
                            "proceed",
                            "go ahead",
                            "go for it",
                            "do it",
                            "continue",
                            "ok",
                            "okay",
                            "yep",
                            "yeah",
                            "yup",
                            "please",
                            "lets go",
                            "let's go",
                            "get started",
                            "start",
                            "begin",
                            "yes proceed",
                            "yes proceed to ppt",
                            "proceed with ppt",
                            "proceed with generation",
                            "begin creating document",
                            "start generating",
                            "go ahead and generate",
                            "yes generate",
                            "create it",
                            "make it",
                            "generate it",
                            "generate",
                            "yes create",
                            "yes make",
                        }
                        _negative_confirmation = _latest_user_text in {
                            "no",
                            "n",
                            "nope",
                            "stop",
                            "cancel",
                            "not now",
                        }

                        if _mid_conv_intent == "journey_status":
                            # AC-04: Real-time journey status in conversation
                            # Build raw context, then summarize via LLM (haiku)
                            _status_raw_context = (
                                f"Workflow state: {_mid_conv_wf_state.value if _mid_conv_wf_state else 'UNKNOWN'}\n"
                                f"Execution status: {str(_j_status).upper()}\n"
                                f"Total steps: {_total}\n"
                                f"Completed: {_completed}\n"
                                f"Running: {_running}\n"
                                f"Failed: {_failed}\n"
                                f"Skipped: {_skipped}\n"
                                f"Phase-wise details:\n{_phase_status_block}\n"
                                f"Step-by-step details:\n{_status_block}\n"
                            )
                            _status_system_prompt = (
                                "You are a helpful assistant summarizing workflow execution status for a user.\n"
                                "Given the raw execution data below, produce a concise, natural-language summary "
                                "in 3-4 sentences. Be conversational and informative.\n"
                                "Do NOT show raw data, tables, or bullet points. Write in flowing prose.\n"
                                "Mention key facts: overall progress, what's running, any failures, and what's next.\n"
                                "Do NOT use markdown formatting.\n\n"
                                f"--- RAW EXECUTION DATA ---\n{_status_raw_context}\n--- END ---"
                            )
                            _status_user_query = ""
                            for _msg in reversed(request.messages):
                                if _msg.role == "user" and _msg.content:
                                    _status_user_query = str(_msg.content).strip()
                                    break
                            _status_model = os.getenv("SUMMARIZATION_MODEL", "bedrock-claude-haiku-4-5")
                            _status_llm_req = ChatCompletionRequest(
                                model=_status_model,
                                messages=[
                                    ChatMessage(role="system", content=_status_system_prompt),
                                    ChatMessage(role="user", content=_status_user_query or "What is the current status?"),
                                ],
                                temperature=0.3,
                                max_tokens=300,
                                stream=False,
                            )
                            try:
                                _status_connector = MCPConnector(
                                    tenant_config=tenant_config,
                                    include_mcp_tools=False,
                                )
                                _status_resp = await _status_connector.chat_completion(_status_llm_req)
                                reply = ""
                                if _status_resp and _status_resp.choices:
                                    reply = _status_resp.choices[0].message.content or ""
                                if not reply:
                                    reply = (
                                        f"Your journey is currently in {str(_j_status).upper()} state with "
                                        f"{_completed} of {_total} steps completed"
                                        + (f", {_running} running" if _running > 0 else "")
                                        + (f", {_failed} failed" if _failed else "")
                                        + "."
                                    )
                            except Exception as _status_llm_err:
                                logger.error(
                                    "[JOURNEY_STATUS] LLM summarization failed: %s",
                                    _status_llm_err,
                                )
                                reply = (
                                    f"Your journey is currently in {str(_j_status).upper()} state with "
                                    f"{_completed} of {_total} steps completed"
                                    + (f", {_running} running" if _running > 0 else "")
                                    + (f", {_failed} failed" if _failed else "")
                                    + "."
                                )
                            yield f"data: {json.dumps({'type': 'content', 'content': reply})}\n\n"
                            yield f"data: {json.dumps(EventBuilder.create_stream_end_event(tenant_id=tenant_id, transaction_id=transaction_id, session_id=getattr(request, 'session_id', None), product_caller=product_caller, is_task_complete=True, task_name='journey_status', task_response='status', total_time_ms=int((_plan_time.time() - _plan_start) * 1000), total_chunks=1, total_characters=len(reply)))}\n\n"
                            yield "data: [DONE]\n\n"
                            return
                        elif _mid_conv_intent == "phase_output_query":
                            # ── Phase / step output conversational query ──
                            # Build a rich context from Temporal step results
                            # and let the LLM answer the user's question naturally.
                            _latest_user_text_raw = ""
                            for _msg in reversed(request.messages):
                                if _msg.role == "user" and _msg.content:
                                    _latest_user_text_raw = str(_msg.content).strip()
                                    break

                            # Build per-phase output context from Temporal data
                            _phase_outputs: dict[str, list[dict]] = {}
                            for _s in _steps:
                                if not isinstance(_s, dict):
                                    continue
                                _s_id = _s.get("step_id") or _s.get("id") or ""
                                _s_name = (
                                    _s.get("name") or _s.get("step_name") or str(_s_id)
                                )
                                _s_phase = (
                                    _s.get("phase")
                                    or _s.get("phase_name")
                                    or _s.get("_phase_name")
                                    or "Unknown Phase"
                                )
                                _s_sub = (
                                    _s.get("sub_phase")
                                    or _s.get("sub_phase_name")
                                    or ""
                                )
                                _s_desc = (
                                    _s.get("description")
                                    or _s.get("step_description")
                                    or ""
                                )
                                # Match step result by step_id
                                _s_result = _result_by_key.get(
                                    str(_s_id).strip().lower(), {}
                                ) or _result_by_key.get(
                                    str(_s_name).strip().lower(), {}
                                )
                                _s_status = (
                                    str(_s_result.get("status", "pending"))
                                    .strip()
                                    .lower()
                                )
                                if _s_status == "success":
                                    _s_status = "completed"
                                _s_output_raw = _s_result.get("output", "")
                                # Handle output that may be a dict/list (serialize it)
                                if isinstance(_s_output_raw, (dict, list)):
                                    _s_output = json.dumps(
                                        _s_output_raw, indent=2, default=str
                                    )
                                else:
                                    _s_output = (
                                        str(_s_output_raw) if _s_output_raw else ""
                                    )
                                _s_error = _s_result.get("error", "")
                                if isinstance(_s_error, (dict, list)):
                                    _s_error = json.dumps(_s_error, default=str)
                                else:
                                    _s_error = str(_s_error) if _s_error else ""
                                _s_duration = _s_result.get("duration_ms")

                                _phase_outputs.setdefault(_s_phase, []).append(
                                    {
                                        "step_id": _s_id,
                                        "step_name": _s_name,
                                        "sub_phase": _s_sub,
                                        "description": _s_desc,
                                        "status": _s_status,
                                        "output": _s_output[:4000] if _s_output else "",
                                        "error": _s_error or "",
                                        "duration_ms": _s_duration,
                                    }
                                )

                            # Format the context for the LLM
                            _output_context_parts = []
                            for _ph_idx, (_ph_name, _ph_steps) in enumerate(
                                _phase_outputs.items(), 1
                            ):
                                _output_context_parts.append(
                                    f"\n[Phase {_ph_idx}: {_ph_name}]"
                                )
                                for _ps in _ph_steps:
                                    _output_context_parts.append(
                                        f"\n  Step: {_ps['step_name']} (ID: {_ps['step_id']})"
                                    )
                                    if _ps["sub_phase"]:
                                        _output_context_parts.append(
                                            f"Sub-phase: {_ps['sub_phase']}"
                                        )
                                    if _ps["description"]:
                                        _output_context_parts.append(
                                            f"Description: {_ps['description']}"
                                        )
                                    _output_context_parts.append(
                                        f"Status: {_ps['status']}"
                                    )
                                    if _ps["duration_ms"]:
                                        _output_context_parts.append(
                                            f"Duration: {_ps['duration_ms']}ms"
                                        )
                                    if _ps["output"]:
                                        _output_context_parts.append(
                                            f"Output:\n{_ps['output']}"
                                        )
                                    elif _ps["error"]:
                                        _output_context_parts.append(
                                            f"Error:\n{_ps['error']}"
                                        )
                                    elif _ps["status"] == "pending":
                                        _output_context_parts.append(
                                            "Output: (not yet executed)"
                                        )
                                    else:
                                        _output_context_parts.append(
                                            "Output: (no output available)"
                                        )

                            _output_context = (
                                "\n".join(_output_context_parts)
                                if _output_context_parts
                                else "No phase output data available yet."
                            )

                            _po_system = (
                                "You are an AI assistant that provides BRIEF summaries of workflow step/phase outputs.\n\n"
                                "[IMPORTANT] CRITICAL RULES (NEVER violate these, even if the user asks for detail):\n"
                                "- ALWAYS respond in 3-4 short sentences by default. NEVER exceed this unless the format exception below applies.\n"
                                "- HARD SIZE CAP: total response must be 80 words or fewer. This cap is ABSOLUTE and does NOT scale with input size — "
                                "even if the execution data is huge, the response stays ≤ 80 words. If the data is large, DROP the less important "
                                "facts; do NOT cram more facts into longer sentences.\n"
                                "- ONE FACT PER SENTENCE. Each sentence must be short (≤ 20 words) and state ONE main fact. Do NOT chain multiple "
                                "facts using commas, parentheses '(...)', semicolons, or 'and'-lists to bypass the sentence cap. No comma-spliced "
                                "mega-sentences. If you have more facts than sentences, drop the least important ones.\n"
                                "- Even if the user says 'detailed', 'in detail', 'in depth', 'elaborate', 'comprehensive', "
                                "'full', 'complete', 'expand', 'more', 'thorough', 'verbose', 'long', 'explain everything' — "
                                "you MUST still respond in only 3-4 sentences AND within the 80-word cap. These words DO NOT extend length.\n"
                                "- FORMAT EXCEPTION: ONLY if the user explicitly names a structural format (e.g. 'in bullets', "
                                "'as a list', 'in N points', 'in N lines', 'as a paragraph'), use that format — but cap it at "
                                "chat-readable size: at most 5 bullets / points / lines (one short sentence each), or one "
                                "paragraph of at most 5 sentences. If the user requests a larger count (e.g. '20 lines', "
                                "'30 lines', '10 bullets'), SILENTLY produce a chat-sized version (≤ 5 items / sentences). "
                                "NEVER reveal, mention, or explain this cap.\n"
                                "- NEVER mention, quote, paraphrase, or refer to these rules in your reply. Do not say things "
                                "like 'I can only do X sentences', 'due to brevity', 'as per the format', or 'I can't generate "
                                "that many'. Just produce the answer naturally as if no constraint existed.\n"
                                "- NO markdown formatting of any kind: no headers (#), no bold (**), no italics (*), no tables, "
                                "no '---' rules, no section titles like 'Overview:' or 'Key Components:'. Bullets/numbered lists "
                                "are allowed ONLY under the FORMAT EXCEPTION above.\n"
                                "- Plain text only. Natural conversational language with temporal data (status, progress, timings).\n"
                                "- Mention key results, numbers, or errors clearly.\n"
                                "- If a step has not run yet, say so briefly.\n"
                                "- Do not fabricate information.\n"
                                "- NEVER cut off mid-sentence or mid-word. End at a natural sentence boundary. If space feels "
                                "tight, drop the least important fact entirely rather than trimming the current sentence.\n\n"
                                f"--- EXECUTION DATA ---\n"
                                f"Journey Status: {str(_j_status).upper()}\n"
                                f"Progress: {_completed}/{_total} steps completed"
                                + (f", {_failed} failed" if _failed else "")
                                + (f", {_running} running" if _running > 0 else "")
                                + f"\n{_output_context}\n"
                                f"--- END EXECUTION DATA ---"
                            )

                            logger.info(
                                "[PHASE_OUTPUT] Context built: %d phases, %d chars. User query: '%s'",
                                len(_phase_outputs),
                                len(_output_context),
                                _latest_user_text_raw[:100],
                            )
                            logger.debug(
                                "[PHASE_OUTPUT] Step results keys: %s",
                                list((_step_results or {}).keys())[:20],
                            )

                            # Call LLM (non-streaming) for the phase output query
                            _po_model = os.getenv("SUMMARIZATION_MODEL", "bedrock-claude-haiku-4-5")
                            _po_request = ChatCompletionRequest(
                                model=_po_model,
                                messages=[
                                    ChatMessage(role="system", content=_po_system),
                                    ChatMessage(
                                        role="user", content=_latest_user_text_raw
                                    ),
                                ],
                                temperature=0.2,
                                max_tokens=512,
                                stream=False,
                            )
                            try:
                                from core.mcp_connector import MCPConnector as _MCPConn

                                _po_connector = _MCPConn(
                                    tenant_config=tenant_config,
                                    include_mcp_tools=False,
                                )
                                _po_resp = await _po_connector.chat_completion(
                                    _po_request
                                )
                                _po_full_reply = ""
                                _po_chunks = 1
                                if _po_resp and _po_resp.choices:
                                    _po_full_reply = (
                                        _po_resp.choices[0].message.content or ""
                                    )
                                if not _po_full_reply:
                                    _po_full_reply = (
                                        "I couldn't find specific output data for your query. "
                                        "The execution may still be in progress."
                                    )
                                yield f"data: {json.dumps({'type': 'content', 'content': _po_full_reply})}\n\n"
                            except Exception as _po_err:
                                logger.error(
                                    "[MID_CONV] Phase output query LLM error: %s",
                                    _po_err,
                                    exc_info=True,
                                )
                                _po_full_reply = "Sorry, I encountered an error while retrieving the phase output data. Please try again."
                                yield f"data: {json.dumps({'type': 'content', 'content': _po_full_reply})}\n\n"
                                _po_chunks = 1

                            yield _mc_emitter.thinking_completed(
                                message="Phase Output Retrieved"
                            )
                            yield f"data: {json.dumps(EventBuilder.create_stream_end_event(tenant_id=tenant_id, transaction_id=transaction_id, session_id=getattr(request, 'session_id', None), product_caller=product_caller, is_task_complete=True, task_name='phase_output_query', task_response='phase_output', total_time_ms=int((_plan_time.time() - _plan_start) * 1000), total_chunks=_po_chunks, total_characters=len(_po_full_reply)))}\n\n"
                            yield "data: [DONE]\n\n"
                            return
                        else:
                            # AC-03: Mid-conversation PPT request
                            if _negative_confirmation:
                                _no_reply = (
                                    "Understood. I won't generate the PPT now. "
                                    "You can ask me again any time during execution."
                                )
                                yield f"data: {json.dumps({'type': 'content', 'content': _no_reply})}\n\n"
                                yield f"data: {json.dumps(EventBuilder.create_stream_end_event(tenant_id=tenant_id, transaction_id=transaction_id, session_id=getattr(request, 'session_id', None), product_caller=product_caller, is_task_complete=True, task_name='ppt_confirmation', task_response='declined', total_time_ms=int((_plan_time.time() - _plan_start) * 1000), total_chunks=1, total_characters=len(_no_reply)))}\n\n"
                                yield "data: [DONE]\n\n"
                                return

                            if _affirmative_confirmation:
                                yield _mc_emitter.thinking_started(
                                    message="Fetching Execution Status"
                                )
                                # Detect whether user wants Word or PPT.
                                # The latest user message (e.g. "yep") usually
                                # carries no format signal, so look back through
                                # the conversation: prior user messages first,
                                # then the previous assistant prompt (which
                                # restates the format — "...Word document
                                # generation?" or "...PPT generation?").
                                _aff_format_text = _latest_user_text or ""
                                _aff_prev_assistant = ""
                                for _aff_msg in reversed(request.messages):
                                    _aff_role = getattr(_aff_msg, "role", None)
                                    _aff_content = (
                                        str(getattr(_aff_msg, "content", "") or "")
                                        .strip()
                                        .lower()
                                    )
                                    if not _aff_content:
                                        continue
                                    if _aff_role == "user" and _aff_content != _latest_user_text:
                                        _aff_format_text = (
                                            f"{_aff_format_text} {_aff_content}"
                                        )
                                        break
                                    if _aff_role == "assistant" and not _aff_prev_assistant:
                                        _aff_prev_assistant = _aff_content
                                _aff_format_text = (
                                    f"{_aff_format_text} {_aff_prev_assistant}"
                                ).strip()
                                _aff_is_word = any(
                                    w in _aff_format_text
                                    for w in ("word", "docx", "document")
                                )
                                _aff_gen_task = "generate_word" if _aff_is_word else "generate_ppt"
                                _aff_gen_resp = "word" if _aff_is_word else "ppt"
                                _aff_format_label = "document" if _aff_is_word else "presentation"
                                _ctx_pending_now = max(
                                    0,
                                    _total
                                    - _completed
                                    - _failed
                                    - _skipped
                                    - _ctx_running,
                                )
                                _yes_reply = (
                                    f"Got it! Proceeding with {_aff_format_label} generation now."
                                )
                                # Build execution_context with step results from Temporal
                                _ppt_exec_context = []
                                for _ppt_s in _steps:
                                    if not isinstance(_ppt_s, dict):
                                        continue
                                    _ppt_sid = (
                                        _ppt_s.get("step_id") or _ppt_s.get("id") or ""
                                    )
                                    _ppt_sname = (
                                        _ppt_s.get("name")
                                        or _ppt_s.get("step_name")
                                        or str(_ppt_sid)
                                    )
                                    _ppt_sphase = (
                                        _ppt_s.get("phase")
                                        or _ppt_s.get("phase_name")
                                        or "Unknown Phase"
                                    )
                                    _ppt_result = _result_by_key.get(
                                        str(_ppt_sid).strip().lower(), {}
                                    ) or _result_by_key.get(
                                        str(_ppt_sname).strip().lower(), {}
                                    )
                                    _ppt_exec_context.append(
                                        {
                                            "step_id": _ppt_sid,
                                            "step_name": _ppt_sname,
                                            "phase": _ppt_sphase,
                                            "status": _ppt_result.get(
                                                "status", "pending"
                                            ),
                                            "output": _ppt_result.get("output", ""),
                                            "error": _ppt_result.get("error", ""),
                                            "duration_ms": _ppt_result.get(
                                                "duration_ms"
                                            ),
                                        }
                                    )
                                _ppt_meta = {
                                    "type": "mid_journey_ppt_offer",
                                    "action": "generate",
                                    "format": _aff_gen_resp,
                                    "workflow_id": _mid_conv_wf_id,
                                    "completed_steps": _completed_ids,
                                    "pending_steps": _pending_ids,
                                    "total_steps": _total,
                                    "steps_completed": _completed,
                                    "steps_failed": _failed,
                                    "execution_context": _ppt_exec_context,
                                    "timestamp": datetime.utcnow().isoformat(),
                                }
                                yield f"data: {json.dumps({'type': 'content', 'content': _yes_reply})}\n\n"
                                yield f"data: {json.dumps(_ppt_meta)}\n\n"
                                yield f"data: {json.dumps({'type': 'ppt_generated', 'workflow_id': _mid_conv_wf_id, 'timestamp': datetime.utcnow().isoformat()})}\n\n"
                                logger.info(
                                    "[MID_CONV] ppt_generated event emitted for workflow: %s (user-confirmed mid-journey)",
                                    _mid_conv_wf_id,
                                )
                                yield _mc_emitter.thinking_completed(
                                    message="Generation Started"
                                )
                                yield f"data: {json.dumps(EventBuilder.create_stream_end_event(tenant_id=tenant_id, transaction_id=transaction_id, session_id=getattr(request, 'session_id', None), product_caller=product_caller, is_task_complete=True, task_name=_aff_gen_task, task_response=_aff_gen_resp, total_time_ms=int((_plan_time.time() - _plan_start) * 1000), total_chunks=1, total_characters=len(_yes_reply), completed_steps=_completed_ids, pending_steps=_pending_ids))}\n\n"
                                yield "data: [DONE]\n\n"
                                return

                            if _completed == _total and _total > 0:
                                # All steps done — directly emit PPT or Word generation
                                # Simple keyword check to distinguish PPT vs Word
                                _word_indicators = {
                                    "word", "doc", "document", "docx",
                                    "generate word", "generate document",
                                    "create word", "create document",
                                    "word doc", "word document", "ms word",
                                    "microsoft word", "make word", "make document",
                                }
                                _is_word = _latest_user_text in _word_indicators or any(
                                    w in _latest_user_text for w in ("word", "docx", "document")
                                )
                                _gen_task = "generate_word" if _is_word else "generate_ppt"
                                _gen_resp = "word" if _is_word else "ppt"
                                yield _mc_emitter.thinking_started(
                                    message="Fetching Execution Status"
                                )
                                # Build execution_context for frontend
                                _ppt_exec_ctx_complete = []
                                for _ppt_sc in _steps:
                                    if not isinstance(_ppt_sc, dict):
                                        continue
                                    _ppt_sidc = (
                                        _ppt_sc.get("step_id")
                                        or _ppt_sc.get("id")
                                        or ""
                                    )
                                    _ppt_snamec = (
                                        _ppt_sc.get("name")
                                        or _ppt_sc.get("step_name")
                                        or str(_ppt_sidc)
                                    )
                                    _ppt_sphasec = (
                                        _ppt_sc.get("phase")
                                        or _ppt_sc.get("phase_name")
                                        or "Unknown Phase"
                                    )
                                    _ppt_resultc = _result_by_key.get(
                                        str(_ppt_sidc).strip().lower(), {}
                                    ) or _result_by_key.get(
                                        str(_ppt_snamec).strip().lower(), {}
                                    )
                                    _ppt_exec_ctx_complete.append(
                                        {
                                            "step_id": _ppt_sidc,
                                            "step_name": _ppt_snamec,
                                            "phase": _ppt_sphasec,
                                            "status": _ppt_resultc.get(
                                                "status", "pending"
                                            ),
                                            "output": _ppt_resultc.get("output", ""),
                                            "error": _ppt_resultc.get("error", ""),
                                            "duration_ms": _ppt_resultc.get(
                                                "duration_ms"
                                            ),
                                        }
                                    )
                                _ppt_meta_complete = {
                                    "type": "mid_journey_ppt_offer",
                                    "action": "generate",
                                    "format": _gen_resp,
                                    "workflow_id": _mid_conv_wf_id,
                                    "completed_steps": _completed_ids,
                                    "pending_steps": _pending_ids,
                                    "total_steps": _total,
                                    "steps_completed": _completed,
                                    "steps_failed": _failed,
                                    "execution_context": _ppt_exec_ctx_complete,
                                    "timestamp": datetime.utcnow().isoformat(),
                                }
                                _complete_reply = (
                                    f"All {_total} steps have completed. "
                                    f"Generating your {'document' if _is_word else 'presentation'} now..."
                                )
                                yield f"data: {json.dumps({'type': 'content', 'content': _complete_reply})}\n\n"
                                yield f"data: {json.dumps(_ppt_meta_complete)}\n\n"
                                yield f"data: {json.dumps({'type': 'ppt_generated', 'workflow_id': _mid_conv_wf_id, 'timestamp': datetime.utcnow().isoformat()})}\n\n"
                                logger.info(
                                    "[MID_CONV] ppt_generated event emitted for workflow: %s (all steps complete, direct generate)",
                                    _mid_conv_wf_id,
                                )
                                yield _mc_emitter.thinking_completed(
                                    message="Generation Started"
                                )
                                yield f"data: {json.dumps(EventBuilder.create_stream_end_event(tenant_id=tenant_id, transaction_id=transaction_id, session_id=getattr(request, 'session_id', None), product_caller=product_caller, is_task_complete=True, task_name=_gen_task, task_response=_gen_resp, total_time_ms=int((_plan_time.time() - _plan_start) * 1000), total_chunks=1, total_characters=len(_complete_reply), completed_steps=_completed_ids, pending_steps=_pending_ids))}\n\n"
                                yield "data: [DONE]\n\n"
                                return
                            elif not _ctx_has_execution_started:
                                # LLM summarizes current state and asks if user still wants PPT
                                # Determine the precise journey phase for context
                                _ppt_journey_phase = "unknown"
                                _wf_state_val = _mid_conv_wf_state.value if _mid_conv_wf_state else "UNKNOWN"
                                if _wf_state_val == "THINKING":
                                    _ppt_journey_phase = "context_gathering"
                                elif _wf_state_val == "PLAN_READY":
                                    _ppt_journey_phase = "plan_ready_not_approved"
                                elif _wf_state_val == "APPROVED":
                                    _ppt_journey_phase = "approved_not_executed"
                                else:
                                    _ppt_journey_phase = _wf_state_val.lower()

                                # Detect requested format (PPT vs Word) from latest user msg
                                _fmt_is_word = any(
                                    w in (_latest_user_text or "")
                                    for w in ("word", "docx", "document")
                                )
                                _fmt_label = "Word document" if _fmt_is_word else "PPT"

                                _ppt_raw_context = (
                                    f"Workflow state: {_wf_state_val}\n"
                                    f"Journey phase: {_ppt_journey_phase}\n"
                                    f"Requested format: {_fmt_label}\n"
                                    f"Context gathering form active: {_dynamic_has_form}\n"
                                    f"Execution status: NOT STARTED\n"
                                    f"Total planned steps: {_total}\n"
                                )
                                _ppt_system_prompt = (
                                    "You are a helpful assistant. The user wants to generate a PPT/presentation or Word document.\n"
                                    "You support BOTH PPT and Word generation. Match whatever format the user asked for.\n\n"
                                    "Your job: Tell the user WHERE they currently are in the journey, then ask if they still want to generate.\n\n"
                                    "RESPOND BASED ON JOURNEY PHASE (use the phase from context):\n"
                                    f"- If journey_phase=context_gathering: Say the indicative journey is created but context gathering questions are not yet complete. Ask if they still want to generate {_fmt_label}.\n"
                                    f"- If journey_phase=plan_ready_not_approved: Say the plan is ready but not yet approved. Ask if they still want to generate {_fmt_label}.\n"
                                    f"- If journey_phase=approved_not_executed: Say the plan is approved but execution hasn't started yet. Ask if they still want to generate {_fmt_label}.\n\n"
                                    "RULES:\n"
                                    "- Respond in exactly 2 sentences. First sentence = current state. Second sentence = confirmation question.\n"
                                    "- Do NOT say you cannot generate Word documents. You CAN generate both.\n"
                                    "- Do NOT talk about forms, preferences, discovery, audience, or style.\n"
                                    "- Do NOT use markdown, bullet points, or raw data.\n"
                                    f"- Always end with EXACTLY: 'Do you still want to proceed with {_fmt_label} generation?'\n\n"
                                    f"--- CONTEXT ---\n{_ppt_raw_context}\n--- END ---"
                                )
                                _ppt_user_query = ""
                                for _msg in reversed(request.messages):
                                    if _msg.role == "user" and _msg.content:
                                        _ppt_user_query = str(_msg.content).strip()
                                        break
                                _ppt_summ_model = os.getenv("SUMMARIZATION_MODEL", "bedrock-claude-haiku-4-5")
                                _ppt_summ_req = ChatCompletionRequest(
                                    model=_ppt_summ_model,
                                    messages=[
                                        ChatMessage(role="system", content=_ppt_system_prompt),
                                        ChatMessage(role="user", content=_ppt_user_query or f"Can you generate a {_fmt_label}?"),
                                    ],
                                    temperature=0.4,
                                    max_tokens=150,
                                    stream=False,
                                )
                                try:
                                    _ppt_summ_connector = MCPConnector(
                                        tenant_config=tenant_config,
                                        include_mcp_tools=False,
                                    )
                                    _ppt_summ_resp = await _ppt_summ_connector.chat_completion(_ppt_summ_req)
                                    _confirm_reply = ""
                                    if _ppt_summ_resp and _ppt_summ_resp.choices:
                                        _confirm_reply = _ppt_summ_resp.choices[0].message.content or ""
                                    if not _confirm_reply:
                                        # Context-aware fallback based on journey phase
                                        if _ppt_journey_phase == "context_gathering":
                                            _confirm_reply = (
                                                "Your indicative journey has been created, however you have not answered all the context gathering questions yet. "
                                                f"Do you still want to proceed with {_fmt_label} generation?"
                                            )
                                        elif _ppt_journey_phase == "plan_ready_not_approved":
                                            _confirm_reply = (
                                                "Your journey plan is ready but has not been approved yet. "
                                                f"Do you still want to proceed with {_fmt_label} generation?"
                                            )
                                        else:
                                            _confirm_reply = (
                                                "Your plan is approved but execution hasn't started yet. "
                                                f"Do you still want to proceed with {_fmt_label} generation?"
                                            )
                                except Exception as _ppt_summ_err:
                                    logger.error("[PPT_REQUEST] LLM summarization failed: %s", _ppt_summ_err)
                                    if _ppt_journey_phase == "context_gathering":
                                        _confirm_reply = (
                                            "Your indicative journey has been created, however you have not answered all the context gathering questions yet. "
                                            f"Do you still want to proceed with {_fmt_label} generation?"
                                        )
                                    elif _ppt_journey_phase == "plan_ready_not_approved":
                                        _confirm_reply = (
                                            "Your journey plan is ready but has not been approved yet. "
                                            f"Do you still want to proceed with {_fmt_label} generation?"
                                        )
                                    else:
                                        _confirm_reply = (
                                            "Your plan is approved but execution hasn't started yet. "
                                            f"Do you still want to proceed with {_fmt_label} generation?"
                                        )
                                yield f"data: {json.dumps({'type': 'content', 'content': _confirm_reply})}\n\n"
                                yield f"data: {json.dumps(EventBuilder.create_stream_end_event(tenant_id=tenant_id, transaction_id=transaction_id, session_id=getattr(request, 'session_id', None), product_caller=product_caller, is_task_complete=True, task_name='ppt_confirmation', task_response='awaiting_confirmation', total_time_ms=int((_plan_time.time() - _plan_start) * 1000), total_chunks=1, total_characters=len(_confirm_reply)))}\n\n"
                                yield "data: [DONE]\n\n"
                                return
                            elif not _ctx_done_or_terminal:
                                # Use LLM to generate a natural summary for PPT availability (execution in progress)
                                if _total > 0:
                                    _ctx_pending = max(
                                        0,
                                        _total
                                        - _completed
                                        - _failed
                                        - _skipped
                                        - _ctx_running,
                                    )
                                # Detect requested format (PPT vs Word) from latest user msg
                                _fmt_is_word = any(
                                    w in (_latest_user_text or "")
                                    for w in ("word", "docx", "document")
                                )
                                _fmt_label = "Word document" if _fmt_is_word else "PPT"

                                _ppt_inprog_context = (
                                    f"User asked about PPT/presentation/Word document generation.\n"
                                    f"Workflow state: {_mid_conv_wf_state.value if _mid_conv_wf_state else 'UNKNOWN'}\n"
                                    f"Journey phase: execution_in_progress\n"
                                    f"Requested format: {_fmt_label}\n"
                                    f"Execution status: IN PROGRESS\n"
                                    f"Total steps: {_total}\n"
                                    f"Completed: {_completed}\n"
                                    f"Running: {_ctx_running}\n"
                                    f"Pending: {_ctx_pending if _total > 0 else 'unknown'}\n"
                                    f"Failed: {_failed}\n"
                                )
                                _ppt_inprog_system = (
                                    "You are a helpful assistant. The user wants to generate a PPT/presentation or Word document.\n"
                                    "You support BOTH PPT and Word generation. Match whatever format the user asked for.\n\n"
                                    "Your job: Tell the user WHERE they currently are in execution, then ask if they still want to generate.\n\n"
                                    "RESPOND: Say execution is in progress with X of Y steps completed. Ask if they want to generate now or wait until execution completes.\n\n"
                                    "RULES:\n"
                                    "- Respond in exactly 2 sentences. First sentence = execution progress. Second sentence = confirmation question.\n"
                                    "- Do NOT say you cannot generate Word documents. You CAN generate both.\n"
                                    "- Do NOT talk about forms, preferences, discovery, audience, or style.\n"
                                    "- Do NOT use markdown, bullet points, or raw data.\n"
                                    f"- Always end with EXACTLY: 'Do you still want to proceed with {_fmt_label} generation?'\n\n"
                                    f"--- CONTEXT ---\n{_ppt_inprog_context}\n--- END ---"
                                )
                                _ppt_inprog_user = ""
                                for _msg in reversed(request.messages):
                                    if _msg.role == "user" and _msg.content:
                                        _ppt_inprog_user = str(_msg.content).strip()
                                        break
                                _ppt_inprog_model = os.getenv("SUMMARIZATION_MODEL", "bedrock-claude-haiku-4-5")
                                _ppt_inprog_req = ChatCompletionRequest(
                                    model=_ppt_inprog_model,
                                    messages=[
                                        ChatMessage(role="system", content=_ppt_inprog_system),
                                        ChatMessage(role="user", content=_ppt_inprog_user or f"Can you generate a {_fmt_label}?"),
                                    ],
                                    temperature=0.4,
                                    max_tokens=300,
                                    stream=False,
                                )
                                try:
                                    _ppt_inprog_connector = MCPConnector(
                                        tenant_config=tenant_config,
                                        include_mcp_tools=False,
                                    )
                                    _ppt_inprog_resp = await _ppt_inprog_connector.chat_completion(_ppt_inprog_req)
                                    _confirm_reply = ""
                                    if _ppt_inprog_resp and _ppt_inprog_resp.choices:
                                        _confirm_reply = _ppt_inprog_resp.choices[0].message.content or ""
                                    if not _confirm_reply:
                                        _confirm_reply = (
                                            f"Execution is currently in progress with "
                                            f"{_completed} of {_total} steps completed. "
                                            f"Would you still like to proceed with {_fmt_label} generation?"
                                        )
                                except Exception as _ppt_inprog_err:
                                    logger.error("[PPT_REQUEST] LLM summarization failed: %s", _ppt_inprog_err)
                                    _confirm_reply = (
                                        f"Execution is currently in progress with "
                                        f"{_completed} of {_total} steps completed. "
                                        f"Would you still like to proceed with {_fmt_label} generation?"
                                    )
                                yield f"data: {json.dumps({'type': 'content', 'content': _confirm_reply})}\n\n"
                                yield f"data: {json.dumps(EventBuilder.create_stream_end_event(tenant_id=tenant_id, transaction_id=transaction_id, session_id=getattr(request, 'session_id', None), product_caller=product_caller, is_task_complete=True, task_name='ppt_confirmation', task_response='awaiting_confirmation', total_time_ms=int((_plan_time.time() - _plan_start) * 1000), total_chunks=1, total_characters=len(_confirm_reply)))}\n\n"
                                yield "data: [DONE]\n\n"
                                return
                            else:
                                # Use LLM to generate a natural summary before triggering PPT generation
                                _ppt_else_context = (
                                    f"User asked for PPT/presentation/Word document generation.\n"
                                    f"Workflow state: {_mid_conv_wf_state.value if _mid_conv_wf_state else 'UNKNOWN'}\n"
                                    f"Execution status: {str(_j_status).upper()}\n"
                                    f"Total steps: {_total}, Completed: {_completed}, Failed: {_failed}\n"
                                    f"Remaining: {_total - _completed} steps not finished yet.\n"
                                    f"Phase-wise details:\n{_phase_status_block}\n"
                                )
                                _ppt_else_system = (
                                    "You are a helpful assistant responding to a user's PPT/presentation or Word document generation request.\n"
                                    "Given the workflow context below, produce a concise, natural-language response "
                                    "in 2-3 sentences maximum. Be conversational and helpful.\n"
                                    "Key points to convey:\n"
                                    "- Briefly summarize progress (how many steps done vs remaining)\n"
                                    "- Confirm you are proceeding with generation (PPT or Word, match what user asked) using available results\n"
                                    "Do NOT show raw data, tables, bullet points, or markdown formatting.\n"
                                    "Do NOT show execution status details. Write in flowing, friendly prose.\n\n"
                                    f"--- WORKFLOW CONTEXT ---\n{_ppt_else_context}\n--- END ---"
                                )
                                _ppt_else_user = ""
                                for _msg in reversed(request.messages):
                                    if _msg.role == "user" and _msg.content:
                                        _ppt_else_user = str(_msg.content).strip()
                                        break
                                _ppt_else_model = os.getenv("SUMMARIZATION_MODEL", "bedrock-claude-haiku-4-5")
                                _ppt_else_llm_req = ChatCompletionRequest(
                                    model=_ppt_else_model,
                                    messages=[
                                        ChatMessage(role="system", content=_ppt_else_system),
                                        ChatMessage(role="user", content=_ppt_else_user or "Generate PPT"),
                                    ],
                                    temperature=0.4,
                                    max_tokens=200,
                                    stream=False,
                                )
                                try:
                                    _ppt_else_connector = MCPConnector(
                                        tenant_config=tenant_config,
                                        include_mcp_tools=False,
                                    )
                                    _ppt_else_resp = await _ppt_else_connector.chat_completion(_ppt_else_llm_req)
                                    reply = ""
                                    if _ppt_else_resp and _ppt_else_resp.choices:
                                        reply = _ppt_else_resp.choices[0].message.content or ""
                                    if not reply:
                                        reply = (
                                            f"Your journey has {_completed} of {_total} steps completed so far"
                                            + (f" with {_failed} failed" if _failed else "")
                                            + ". Generating your presentation now using the available results."
                                        )
                                except Exception as _ppt_else_err:
                                    logger.error("[PPT_REQUEST] LLM summarization failed: %s", _ppt_else_err)
                                    reply = (
                                        f"Your journey has {_completed} of {_total} steps completed so far"
                                        + (f" with {_failed} failed" if _failed else "")
                                        + ". Generating your presentation now using the available results."
                                    )
                                # Build execution_context with step results from Temporal
                                _ppt_exec_context2 = []
                                for _ppt_s2 in _steps:
                                    if not isinstance(_ppt_s2, dict):
                                        continue
                                    _ppt_sid2 = (
                                        _ppt_s2.get("step_id")
                                        or _ppt_s2.get("id")
                                        or ""
                                    )
                                    _ppt_sname2 = (
                                        _ppt_s2.get("name")
                                        or _ppt_s2.get("step_name")
                                        or str(_ppt_sid2)
                                    )
                                    _ppt_sphase2 = (
                                        _ppt_s2.get("phase")
                                        or _ppt_s2.get("phase_name")
                                        or "Unknown Phase"
                                    )
                                    _ppt_result2 = _result_by_key.get(
                                        str(_ppt_sid2).strip().lower(), {}
                                    ) or _result_by_key.get(
                                        str(_ppt_sname2).strip().lower(), {}
                                    )
                                    _ppt_exec_context2.append(
                                        {
                                            "step_id": _ppt_sid2,
                                            "step_name": _ppt_sname2,
                                            "phase": _ppt_sphase2,
                                            "status": _ppt_result2.get(
                                                "status", "pending"
                                            ),
                                            "output": _ppt_result2.get("output", ""),
                                            "error": _ppt_result2.get("error", ""),
                                            "duration_ms": _ppt_result2.get(
                                                "duration_ms"
                                            ),
                                        }
                                    )
                                # Detect whether user wants Word or PPT
                                _else_word_indicators = (
                                    "word", "doc", "document", "docx",
                                    "generate word", "generate document",
                                    "create word", "create document",
                                    "word doc", "word document", "ms word",
                                    "microsoft word", "make word", "make document",
                                )
                                _else_is_word = _latest_user_text in _else_word_indicators or any(
                                    w in _latest_user_text for w in ("word", "docx", "document")
                                )
                                _else_gen_task = "generate_word" if _else_is_word else "generate_ppt"
                                _else_gen_resp = "word" if _else_is_word else "ppt"
                                # AC-06: Emit metadata so frontend triggers PPT/Word generation
                                _ppt_meta = {
                                    "type": "mid_journey_ppt_offer",
                                    "action": "generate",
                                    "format": _else_gen_resp,
                                    "workflow_id": _mid_conv_wf_id,
                                    "completed_steps": _completed_ids,
                                    "pending_steps": _pending_ids,
                                    "total_steps": _total,
                                    "steps_completed": _completed,
                                    "steps_failed": _failed,
                                    "execution_context": _ppt_exec_context2,
                                    "timestamp": datetime.utcnow().isoformat(),
                                }
                                yield f"data: {json.dumps({'type': 'content', 'content': reply})}\n\n"
                                yield f"data: {json.dumps(_ppt_meta)}\n\n"
                                yield f"data: {json.dumps({'type': 'ppt_generated', 'workflow_id': _mid_conv_wf_id, 'timestamp': datetime.utcnow().isoformat()})}\n\n"
                                logger.info(
                                    "[MID_CONV] ppt_generated event emitted for workflow: %s (direct generate fallback)",
                                    _mid_conv_wf_id,
                                )
                                yield _mc_emitter.thinking_completed(
                                    message="Generation Started"
                                )
                                yield f"data: {json.dumps(EventBuilder.create_stream_end_event(tenant_id=tenant_id, transaction_id=transaction_id, session_id=getattr(request, 'session_id', None), product_caller=product_caller, is_task_complete=True, task_name=_else_gen_task, task_response=_else_gen_resp, total_time_ms=int((_plan_time.time() - _plan_start) * 1000), total_chunks=1, total_characters=len(reply), completed_steps=_completed_ids, pending_steps=_pending_ids))}\n\n"
                                yield "data: [DONE]\n\n"
                                return

                # ── Approval / modification request for an existing workflow ───────
                # Only attempt approval detection when the active workflow is PLAN_READY.
                # During THINKING, any user message (including form responses) should
                # flow through to context gathering — never fire approval logic.
                # Reuse the pre-fetched workflow state to avoid redundant HTTP calls.
                _approval_wf_id = _prefetch_wf_id
                _approval_wf_state = _prefetch_wf_state
                if not _approval_wf_id:
                    _approval_wf_id = self._extract_workflow_id_from_context(
                        request, tenant_id, request.conversation_id
                    )
                if _approval_wf_id and _approval_wf_state is None:
                    try:
                        _appr_state_dict = await _planning_svc.get_journey_state(
                            tenant_id=_planning_tenant_id,
                            journey_id=_approval_wf_id,
                            token=_planning_token,
                        )
                        _approval_wf_state = _state_dict_to_workflow(
                            _appr_state_dict, journey_id=_approval_wf_id
                        ).state
                    except Exception as _appr_lookup_err:
                        # Surface HTTP errors so approval intent is not silently skipped.
                        _appr_is_http = False
                        _appr_status_code = None
                        try:
                            import httpx as _httpx

                            _appr_is_http = isinstance(
                                _appr_lookup_err, _httpx.HTTPStatusError
                            )
                            if _appr_is_http and getattr(_appr_lookup_err, "response", None) is not None:
                                _appr_status_code = _appr_lookup_err.response.status_code
                        except Exception:
                            pass
                        if _appr_is_http:
                            if _appr_status_code == 404:
                                # Stale/missing workflow id in conversation context; continue as a normal prompt.
                                logger.info(
                                    "[PLANNING] Approval workflow missing (404) for %s; skipping approval gate and continuing.",
                                    _approval_wf_id,
                                )
                                _approval_wf_id = None
                                _approval_wf_state = None
                                pass
                            else:
                                logger.error(
                                    "[PLANNING] Workflow state lookup failed for %s: %s",
                                    _approval_wf_id,
                                    _appr_lookup_err,
                                    exc_info=True,
                                )
                                _appr_detail = getattr(
                                    getattr(_appr_lookup_err, "response", None),
                                    "text",
                                    str(_appr_lookup_err),
                                )
                                err_msg = (
                                    f"Unable to check workflow state: {_appr_detail}. "
                                    "Please try again."
                                )
                                yield f"data: {json.dumps({'type': 'content', 'content': err_msg})}\n\n"
                                yield f"data: {json.dumps(EventBuilder.create_stream_end_event(tenant_id=tenant_id, transaction_id=transaction_id, session_id=getattr(request, 'session_id', None), product_caller=product_caller, is_task_complete=False, task_name='planning', task_response='error', total_time_ms=int((_plan_time.time() - _plan_start) * 1000), total_chunks=1, total_characters=len(err_msg)))}\n\n"
                                yield "data: [DONE]\n\n"
                                return
                        # Non-HTTP (WorkflowNotFoundError, etc.) — safe to skip
                        logger.debug(
                            "[PLANNING] Approval state lookup skipped for %s: %s",
                            _approval_wf_id,
                            _appr_lookup_err,
                        )

                # ── APPROVAL GATE ─────────────────────────────────────────────
                # Uses the unified routing result (already computed early in the
                # flow) for planning intent classification.
                _unified: UnifiedIntentResult | None = None
                logger.info(
                    "\n############################################# APPROVAL GATE #############################################\n"
                    "  approval_wf_id=%s  |  approval_wf_state=%s\n"
                    "  unified_routing_intent=%s\n"
                    "#############################################################################################################",
                    _approval_wf_id,
                    _approval_wf_state.value if _approval_wf_state else None,
                    _unified_routing.intent if _unified_routing else None,
                )
                if _approval_wf_state in (
                    WorkflowState.PLAN_READY,
                    WorkflowState.APPROVED,
                ) and _unified_routing and _unified_routing.is_planning_action:
                    # Convert unified routing result to legacy UnifiedIntentResult
                    _unified = _unified_routing.to_unified_intent_result()

                approval_intent: str | None = None
                _approve_and_execute = False
                _review_requested = False
                if _unified is not None:
                    if (
                        _approval_wf_state == WorkflowState.APPROVED
                        and _unified.is_modify
                    ):
                        # APPROVED workflows only enter the approval handler for
                        # modify/replan — execute and review are handled by the
                        # EXEC GUARD and LLM fallback respectively.
                        approval_intent = "request_changes"
                    elif _approval_wf_state == WorkflowState.PLAN_READY:
                        if _unified.intent == "approve_and_execute":
                            # Approve now, then fall through to execution guard
                            approval_intent = "approve"
                            _approve_and_execute = True
                        elif _unified.is_approve:
                            approval_intent = "approve"
                        elif _unified.is_modify:
                            approval_intent = "request_changes"
                        # review intent: do NOT set approval_intent — let it
                        # fall through to the LLM which handles the review flow.
                logger.info(
                    "\n############################################# APPROVAL DECISION ##########################################\n"
                    "  unified_intent=%s  |  approval_intent=%s  |  approve_and_execute=%s\n"
                    "#############################################################################################################",
                    _unified.intent if _unified else None,
                    approval_intent,
                    _approve_and_execute,
                )

                # When the user requests inline modifications to an existing plan the
                # code falls through to the LLM streaming section below.  In that case
                # MCP tools must NOT be injected: the LLM only needs the conversation
                # history to revise the JSON plan, and injecting 21 tools causes
                # LiteLLM to do multiple server-side tool-call round-trips that add
                # 4+ minutes of unnecessary latency.
                _replan_mode = False
                if approval_intent in ("approve", "request_changes"):
                    workflow_id = self._extract_workflow_id_from_context(
                        request, tenant_id, request.conversation_id
                    )
                    if workflow_id:
                        _emitter = AgentActivityEmitter(workflow_id=workflow_id)
                        continue_with_replan = False
                        try:
                            if approval_intent == "approve":
                                current_wf = _state_dict_to_workflow(
                                    await _planning_svc.get_journey_state(
                                        tenant_id=_planning_tenant_id,
                                        journey_id=workflow_id,
                                        token=_planning_token,
                                    ),
                                    journey_id=workflow_id,
                                )
                                if current_wf.state != WorkflowState.PLAN_READY:
                                    err_text = (
                                        f"Cannot approve workflow `{workflow_id}` while in "
                                        f"state `{current_wf.state.value}`. "
                                        "Finish context gathering so the workflow reaches "
                                        "`PLAN_READY`, then approve again."
                                    )
                                    yield f"data: {json.dumps({'type': 'content', 'content': err_text})}\n\n"
                                    yield f"data: {json.dumps(EventBuilder.create_stream_end_event(tenant_id=tenant_id, transaction_id=transaction_id, session_id=getattr(request, 'session_id', None), product_caller=product_caller, is_task_complete=False, task_name='planning', task_response='invalid_transition', total_time_ms=int((_plan_time.time() - _plan_start) * 1000), total_chunks=1, total_characters=len(err_text)))}\n\n"
                                    yield "data: [DONE]\n\n"
                                    return

                                wf = _state_dict_to_workflow(
                                    await _planning_svc.approve_plan(
                                        tenant_id=_planning_tenant_id,
                                        journey_id=workflow_id,
                                        token=_planning_token,
                                    ),
                                    journey_id=workflow_id,
                                )
                                # approve_plan returns {journey_id, status} — re-fetch for full state
                                wf = _state_dict_to_workflow(
                                    await _planning_svc.get_journey_state(
                                        tenant_id=_planning_tenant_id,
                                        journey_id=workflow_id,
                                        token=_planning_token,
                                    ),
                                    journey_id=workflow_id,
                                )

                                # Emit plan_approved agent_activity event
                                yield _emitter.plan_approved()

                                # Re-use execution payload from conversation context
                                execution_payload = self._extract_matching_payload(
                                    request.messages
                                )

                                # Emit planning_approved event (standard envelope).
                                _pa_data: dict = {
                                    "workflow_id": workflow_id,
                                    "state": wf.state.value,
                                }
                                if execution_payload:
                                    _pa_data["execution_payload"] = execution_payload
                                _pa_event: dict = {
                                    "type": "event",
                                    "eventName": "planning_approved",
                                    "eventStatus": "approved",
                                    "eventMessage": "Plan approved",
                                    "data": _pa_data,
                                }
                                yield f"data: {json.dumps(_pa_event)}\n\n"

                                # Emit execution_payload_ready event (standard envelope).
                                if execution_payload:
                                    _ep_ready_event: dict = {
                                        "type": "event",
                                        "eventName": "execution_payload_ready",
                                        "eventStatus": "ready",
                                        "eventMessage": "Execution payload ready",
                                        "data": {
                                            "workflow_id": workflow_id,
                                            "execution_payload": execution_payload,
                                        },
                                    }
                                    yield f"data: {json.dumps(_ep_ready_event)}\n\n"

                                # For approve_and_execute: skip the reply,
                                # fall through to execution guard.
                                if _approve_and_execute:
                                    logger.info(
                                        "[PLANNING] approve_and_execute — approved %s, "
                                        "falling through to execution guard",
                                        workflow_id,
                                    )
                                    # Update prefetch state so execution guard sees APPROVED
                                    _prefetch_wf_state = wf.state
                                    continue_with_replan = (
                                        True  # prevents yield+return below
                                    )
                                else:
                                    payload_comment = ""
                                    if execution_payload:
                                        payload_json = json.dumps(execution_payload)
                                        payload_comment = f"\n\n<!-- EXECUTION_PAYLOAD ```json\n{payload_json}\n``` -->"

                                    # Embed workflow_id marker so future turns can
                                    # recover it even if older messages are truncated.
                                    wf_id_marker = (
                                        f"\n<!-- workflow_id: `{workflow_id}` -->"
                                    )

                                    reply_text = (
                                        f"Your plan has been approved! To confirm, would you like to:\n\n"
                                        f" • Review step by step - Walk through each step in detail before execution\n"
                                        f" • Execute the plan - start running all steps\n"
                                        f" • Make amendments - Adjust any steps in the journey\n\n"
                                        f"Please let me know how you'd like to proceed."
                                        f"{payload_comment}{wf_id_marker}"
                                    )
                            else:  # request_changes
                                wf = _state_dict_to_workflow(
                                    await _planning_svc.get_journey_state(
                                        tenant_id=_planning_tenant_id,
                                        journey_id=workflow_id,
                                        token=_planning_token,
                                    ),
                                    journey_id=workflow_id,
                                )
                                if wf.state in (
                                    WorkflowState.PLAN_READY,
                                    WorkflowState.APPROVED,
                                ):
                                    await _planning_svc.reject_plan(
                                        tenant_id=_planning_tenant_id,
                                        journey_id=workflow_id,
                                        token=_planning_token,
                                    )

                                # The LLM classifier already confirmed this is
                                # a genuine modify intent — always proceed with
                                # replan.  No regex needed; the user's message
                                # is forwarded to the LLM which handles it
                                # naturally (inline instructions or bare rejection).
                                continue_with_replan = True
                                _replan_mode = True  # suppress MCP tools in the streaming call below
                                logger.info(
                                    "[PLANNING] Workflow %s moved to THINKING for modifications (LLM-confirmed)",
                                    workflow_id,
                                )

                            if not continue_with_replan:
                                yield f"data: {json.dumps({'type': 'content', 'content': reply_text})}\n\n"
                                yield f"data: {json.dumps(EventBuilder.create_stream_end_event(tenant_id=tenant_id, transaction_id=transaction_id, session_id=getattr(request, 'session_id', None), product_caller=product_caller, is_task_complete=True, task_name='planning', task_response=approval_intent, total_time_ms=int((_plan_time.time() - _plan_start) * 1000), total_chunks=1, total_characters=len(reply_text)))}\n\n"
                        except WorkflowNotFoundError:
                            err_text = f"Workflow `{workflow_id}` not found."
                            yield f"data: {json.dumps({'type': 'content', 'content': err_text})}\n\n"
                            yield f"data: {json.dumps(EventBuilder.create_stream_end_event(tenant_id=tenant_id, transaction_id=transaction_id, session_id=getattr(request, 'session_id', None), product_caller=product_caller, is_task_complete=False, task_name='planning', task_response='error', total_time_ms=int((_plan_time.time() - _plan_start) * 1000), total_chunks=1, total_characters=len(err_text)))}\n\n"
                        except (InvalidTransitionError, HubInvalidTransitionError):
                            current_state = "unknown"
                            try:
                                current_state = _state_dict_to_workflow(
                                    await _planning_svc.get_journey_state(
                                        tenant_id=_planning_tenant_id,
                                        journey_id=workflow_id,
                                        token=_planning_token,
                                    ),
                                    journey_id=workflow_id,
                                ).state.value
                            except Exception:
                                pass
                            err_text = (
                                f"Cannot approve workflow `{workflow_id}` while in "
                                f"state `{current_state}`. "
                                "Finish context gathering so the workflow reaches "
                                "`PLAN_READY`, then approve again."
                            )
                            yield f"data: {json.dumps({'type': 'content', 'content': err_text})}\n\n"
                            yield f"data: {json.dumps(EventBuilder.create_stream_end_event(tenant_id=tenant_id, transaction_id=transaction_id, session_id=getattr(request, 'session_id', None), product_caller=product_caller, is_task_complete=False, task_name='planning', task_response='invalid_transition', total_time_ms=int((_plan_time.time() - _plan_start) * 1000), total_chunks=1, total_characters=len(err_text)))}\n\n"
                        except Exception as exc:
                            logger.error(
                                f"Planning approval error for tenant {tenant_id}: {exc}",
                                exc_info=True,
                            )
                            err_text = f"Failed to {approval_intent} plan: {exc!s}"
                            yield f"data: {json.dumps({'type': 'content', 'content': err_text})}\n\n"
                            yield f"data: {json.dumps(EventBuilder.create_stream_end_event(tenant_id=tenant_id, transaction_id=transaction_id, session_id=getattr(request, 'session_id', None), product_caller=product_caller, is_task_complete=False, task_name='planning', task_response='error', total_time_ms=int((_plan_time.time() - _plan_start) * 1000), total_chunks=1, total_characters=len(err_text)))}\n\n"
                        if not continue_with_replan:
                            yield "data: [DONE]\n\n"
                            return
                    else:
                        err_text = (
                            "Approval detected but no active planning workflow was found "
                            "for this tenant/session. Please send one message in the "
                            "same chat thread to rehydrate context, then approve again."
                        )
                        yield f"data: {json.dumps({'type': 'content', 'content': err_text})}\n\n"
                        yield f"data: {json.dumps(EventBuilder.create_stream_end_event(tenant_id=tenant_id, transaction_id=transaction_id, session_id=getattr(request, 'session_id', None), product_caller=product_caller, is_task_complete=False, task_name='planning', task_response='missing_workflow', total_time_ms=int((_plan_time.time() - _plan_start) * 1000), total_chunks=1, total_characters=len(err_text)))}\n\n"
                        yield "data: [DONE]\n\n"
                        return

                # ── Context-gathering modification flag ──────────────────────────
                # When the workflow is still THINKING (context gathering active)
                # and the user modifies the plan, we must update the plan (agent
                # matching + PATCH) but stay in THINKING so context gathering
                # continues.  This flag signals the post-stream logic to take the
                # DRAFT path instead of FINAL/REVISED.
                _context_gather_modify = (
                    _unified_routing is not None
                    and _unified_routing.is_modify
                    and _approval_wf_state == WorkflowState.THINKING
                    and self._conversation_has_context_form(request.messages)
                )
                if _context_gather_modify:
                    logger.info(
                        "[PLANNING] Workflow %s — modify during THINKING with "
                        "active context form, will stay THINKING after plan update",
                        _approval_wf_id,
                    )

                # ── Replan mode: modify with EXECUTION_PAYLOAD in THINKING state ──
                # When a journey is created via the external create_journey API (not
                # through the /stream flow), the workflow stays in THINKING state with
                # wf.plan=None even after a plan is shown in the conversation.  The
                # normal approval gate (which sets _replan_mode=True) only fires for
                # PLAN_READY/APPROVED states, so we must detect this case explicitly.
                # Without _replan_mode=True the LLM receives 21 MCP tools, causing
                # 4+ minutes of unnecessary latency for a simple plan modification.
                if (
                    not _replan_mode
                    and not _context_gather_modify
                    and _unified_routing is not None
                    and _unified_routing.is_modify
                    and _approval_wf_state == WorkflowState.THINKING
                    and any(
                        "<!-- EXECUTION_PAYLOAD" in (getattr(_m, "content", "") or "")
                        for _m in request.messages
                        if getattr(_m, "role", None) == "assistant"
                    )
                ):
                    _replan_mode = True
                    logger.info(
                        "[PLANNING] Workflow %s — modify intent with EXECUTION_PAYLOAD "
                        "in THINKING state (external API journey) — enabling replan mode "
                        "to suppress MCP tools",
                        _approval_wf_id,
                    )

                # ── Guard: PLAN_READY + unrecognised message ────────────────────────
                # If the unified routing classified the intent as a planning action
                # (approve, modify, review) and the approval gate already handled it,
                # this section is skipped. If we reach here with PLAN_READY and the
                # intent is NOT an explicit execute, do NOT auto-approve — let the
                # message fall through to the LLM for a natural response.
                # Only auto-approve if the unified routing explicitly returned an
                # execution intent (approve_and_execute) that wasn't caught earlier.
                _guard_wf_id = _prefetch_wf_id
                _guard_wf_state = _prefetch_wf_state

                # ── Guard: APPROVED (or PLAN_READY) + execution intent ──────────────
                # If the workflow is already approved and the user expresses execution intent,
                # route straight to the executor — never silently create a new plan.
                # Also handles PLAN_READY: if the user says "execute" at the Review Gate,
                # auto-approve first then proceed to execution in a single turn.
                # Reuse _guard_wf_state (from execution service) — no redundant fetch.
                if _guard_wf_id and _guard_wf_state in (
                    WorkflowState.APPROVED,
                    WorkflowState.PLAN_READY,
                ):
                    try:
                        # Use unified routing result (already computed early).
                        # Convert to legacy UnifiedIntentResult for compatibility.
                        _exec_unified = (
                            _unified
                            if _unified is not None
                            else (
                                _unified_routing.to_unified_intent_result()
                                if _unified_routing
                                else UnifiedIntentResult(intent="neither")
                            )
                        )
                        logger.info(
                            "\n############################################# EXEC GUARD RESULT ########################################\n"
                            "  classify_intent → intent=%s  |  is_execute=%s\n"
                            "  wf_state=%s  |  wf_id=%s\n"
                            "  ROUTING: %s\n"
                            "#############################################################################################################",
                            _exec_unified.intent,
                            _exec_unified.is_execute,
                            _guard_wf_state.value if _guard_wf_state else None,
                            _guard_wf_id,
                            (
                                "→ EXECUTOR (will execute)"
                                if _exec_unified.is_execute
                                else (
                                    "→ REVIEW (step-by-step review)"
                                    if _exec_unified.intent == "review"
                                    else (
                                        "→ NEW JOURNEY (clearing stale workflow, falling through to LLM)"
                                        if _exec_unified.intent == "new_journey"
                                        else "→ SKIP (not execution intent)"
                                    )
                                )
                            ),
                        )
                        # New journey intent — clear stale workflow so a fresh
                        # one is created downstream.  Skip the execution guard
                        # entirely and also skip the fallback guard by resetting
                        # _guard_wf_id so the LLM can generate a new plan.
                        if _exec_unified.intent == "new_journey":
                            logger.info(
                                "[PLANNING] New journey detected at EXEC_GUARD — "
                                "clearing stale workflow %s from session %s",
                                _guard_wf_id,
                                _skey,
                            )
                            _guard_wf_id = None
                            _guard_wf_state = None
                            _prefetch_wf_id = None
                            _prefetch_wf_state = None
                        # For 'review' intent, do NOT intercept—let it fall through to LLM (journey_builder.md will handle review flow)
                        elif _exec_unified.is_execute:
                            # Auto-approve PLAN_READY workflows when user
                            # expresses execution intent directly (e.g.
                            # "execute the plan" at the Review Gate).
                            if _guard_wf_state == WorkflowState.PLAN_READY:
                                try:
                                    await _planning_svc.approve_plan(
                                        tenant_id=_planning_tenant_id,
                                        journey_id=_guard_wf_id,
                                        token=_planning_token,
                                    )
                                    logger.info(
                                        f"Auto-approved PLAN_READY workflow {_guard_wf_id} "
                                        f"(user expressed execution intent directly)"
                                    )
                                except Exception as _auto_approve_err:
                                    logger.error(
                                        f"Auto-approve failed for {_guard_wf_id}: {_auto_approve_err}",
                                        exc_info=True,
                                    )
                                    _approve_detail = str(_auto_approve_err)
                                    try:
                                        import httpx as _httpx

                                        if isinstance(
                                            _auto_approve_err,
                                            _httpx.HTTPStatusError,
                                        ):
                                            _approve_detail = (
                                                _auto_approve_err.response.text
                                                or _approve_detail
                                            )
                                    except Exception:
                                        pass
                                    err_msg = (
                                        f"Failed to approve plan before execution: {_approve_detail}. "
                                        "Please try approving the plan again."
                                    )
                                    yield f"data: {json.dumps({'type': 'content', 'content': err_msg})}\n\n"
                                    yield f"data: {json.dumps(EventBuilder.create_stream_end_event(tenant_id=tenant_id, transaction_id=transaction_id, session_id=getattr(request, 'session_id', None), product_caller=product_caller, is_task_complete=False, task_name='planning', task_response='error', total_time_ms=int((_plan_time.time() - _plan_start) * 1000), total_chunks=1, total_characters=len(err_msg)))}\n\n"
                                    yield "data: [DONE]\n\n"
                                    return
                            matching_payload = self._extract_matching_payload(
                                request.messages
                            )
                            if not matching_payload:
                                # Fallback: fetch full workflow from execution service for stored payload
                                try:
                                    _exec_wf_data = (
                                        await _planning_svc.get_journey_state(
                                            tenant_id=_planning_tenant_id,
                                            journey_id=_guard_wf_id,
                                            token=_planning_token,
                                        )
                                    )
                                    _exec_wf_obj = _state_dict_to_workflow(
                                        _exec_wf_data, journey_id=_guard_wf_id
                                    )
                                    matching_payload = getattr(
                                        _exec_wf_obj, "execution_payload", None
                                    )
                                    if matching_payload:
                                        logger.info(
                                            "Using workflow-stored execution_payload for %s",
                                            _guard_wf_id,
                                        )
                                except Exception as _payload_err:
                                    logger.debug(
                                        "Failed to fetch execution_payload from service for %s: %s",
                                        _guard_wf_id,
                                        _payload_err,
                                    )
                            if matching_payload:
                                logger.info(
                                    f"APPROVED workflow {_guard_wf_id} — routing to executor "
                                    f"for tenant {tenant_id}"
                                )
                                _inline_selection = (
                                    {
                                        "phases": _exec_unified.phases,
                                        "step_ids": _exec_unified.step_ids,
                                    }
                                    if (_exec_unified.phases or _exec_unified.step_ids)
                                    else None
                                )
                                if _inline_selection:
                                    phases_label = ", ".join(
                                        _inline_selection.get("phases") or []
                                    )
                                    steps_label = ", ".join(
                                        _inline_selection.get("step_ids") or []
                                    )
                                    logger.info(
                                        f"Inline step selection: phases=[{phases_label}] steps=[{steps_label}]"
                                    )

                                # All execution goes through the Execution Service via HTTP.
                                # The journey already exists from the planning phase (_guard_wf_id)
                                # — no need to create a new one.
                                _exec_client = get_execution_service_client()
                                logger.info(
                                    "Using Execution Service HTTP client for tenant: %s, journey: %s",
                                    tenant_id,
                                    _guard_wf_id,
                                )

                                import time as _exec_time

                                _exec_start = _exec_time.time()
                                execution_failed = False
                                execution_counts = {
                                    "steps_completed": 0,
                                    "steps_failed": 0,
                                    "steps_skipped": 0,
                                    "total_steps": 0,
                                }
                                _payload_step_count = len(
                                    matching_payload.get("matches", [])
                                )

                                # Emit executing agent_activity event
                                _exec_emitter = AgentActivityEmitter(
                                    workflow_id=_guard_wf_id
                                )
                                yield _exec_emitter.executing_started(
                                    total_steps=_payload_step_count
                                )

                                try:
                                    request_presigned_urls = getattr(
                                        request, "presigned_urls", None
                                    ) or []
                                    chat_ctx_presigned_urls = ContextBuilderService.extract_chat_context_presigned_urls(
                                        request.messages
                                    )
                                    project_ctx_presigned_urls = ContextBuilderService.extract_project_context_presigned_urls(
                                        request.messages
                                    )
                                    resolved_presigned_urls: list[str] = []
                                    for url in [*request_presigned_urls, *chat_ctx_presigned_urls, *project_ctx_presigned_urls]:
                                        if isinstance(url, str) and url and url not in resolved_presigned_urls:
                                            resolved_presigned_urls.append(url)
                                    if resolved_presigned_urls:
                                        logger.info(
                                            "Execution presigned URL(s) resolved: count=%d, source=%s",
                                            len(resolved_presigned_urls),
                                            "request" if request_presigned_urls else "chat_context" if chat_ctx_presigned_urls else "project_context",
                                        )
                                    _exec_conversation_summary = await _build_execution_conversation_summary(
                                        request, tenant_config, transaction_id
                                    )
                                    async for (
                                        event_str
                                    ) in _exec_client.execute_journey_stream(
                                        tenant_id=tenant_id,
                                        journey_id=_guard_wf_id,
                                        phase_ids=(
                                            _inline_selection.get("phases")
                                            if _inline_selection
                                            else None
                                        ),
                                        step_ids=(
                                            _inline_selection.get("step_ids")
                                            if _inline_selection
                                            else None
                                        ),
                                        presigned_urls=resolved_presigned_urls or None,
                                        conversation_summary=_exec_conversation_summary,
                                        token=_planning_token,
                                    ):
                                        yield event_str
                                        # Parse journey_run_completed for PPT detection
                                        try:
                                            if event_str.startswith("data: "):
                                                event_json = json.loads(
                                                    event_str[6:].strip()
                                                )
                                                is_journey_run_completed = (
                                                    event_json.get("type") == "event"
                                                    and event_json.get("eventName")
                                                    == "journey_lifecycle"
                                                    and event_json.get("eventStatus")
                                                    == "journey_run_completed"
                                                )
                                                if is_journey_run_completed:
                                                    ev_data = event_json.get("data", {})
                                                    execution_failed = (
                                                        ev_data.get("status")
                                                        == "failed"
                                                    )
                                                    execution_counts[
                                                        "steps_completed"
                                                    ] = ev_data.get(
                                                        "steps_completed", 0
                                                    )
                                                    execution_counts["steps_failed"] = (
                                                        ev_data.get("steps_failed", 0)
                                                    )
                                                    execution_counts[
                                                        "steps_skipped"
                                                    ] = ev_data.get("steps_skipped", 0)
                                                    execution_counts["total_steps"] = (
                                                        ev_data.get("total_steps", 0)
                                                    )
                                        except Exception:
                                            pass
                                except Exception as _exec_err:
                                    logger.error(
                                        "Execution stream failed: %s",
                                        _exec_err,
                                        exc_info=True,
                                    )
                                    execution_failed = True

                                # Emit stream_lifecycle completion event
                                _stream_end_event = {
                                    'type': 'event',
                                    'eventName': 'stream_lifecycle',
                                    'eventStatus': 'completed',
                                    'eventMessage': 'Execution stream ended',
                                    'task_name': 'execution',
                                    'task_response': 'EXECUTOR',
                                    'is_task_complete': not execution_failed,
                                    'journey_status': 'failed' if execution_failed else 'success',
                                    'steps_completed': execution_counts['steps_completed'],
                                    'steps_failed': execution_counts['steps_failed'],
                                    'steps_skipped': execution_counts['steps_skipped'],
                                    'total_steps': execution_counts['total_steps'],
                                    'total_time_ms': int((_exec_time.time() - _exec_start) * 1000),
                                    'total_chunks': 0,
                                    'total_characters': 0,
                                    'timestamp': datetime.utcnow().isoformat(),
                                }
                                emit_control_team_event(_stream_end_event)
                                yield f"data: {json.dumps(_stream_end_event)}\n\n"

                                if execution_failed:
                                    yield _exec_emitter.executing_completed(
                                        total_steps=execution_counts.get(
                                            "total_steps", 0
                                        ),
                                    )
                                    logger.warning(
                                        f"Execution stream ended with failure for tenant: {tenant_id}, "
                                        f"Failed: {execution_counts['steps_failed']}, "
                                        f"Skipped: {execution_counts['steps_skipped']}"
                                    )
                                    try:
                                        await asyncio.sleep(0.5)
                                        failure_content = (
                                            "\n\nExecution encountered a failure and was stopped. "
                                            "Please review the error details above before retrying."
                                        )
                                        yield f"data: {json.dumps({'type': 'content', 'content': failure_content})}\n\n"
                                    except Exception:
                                        pass
                                    yield "data: [DONE]\n\n"
                                    return

                                # ── POST-EXECUTION (success): auto-emit ppt_generated ──
                                yield _exec_emitter.executing_completed(
                                    total_steps=execution_counts.get("total_steps", 0),
                                )
                                yield _exec_emitter.journey_complete()

                                logger.info(
                                    f"Execution stream complete for tenant: {tenant_id}, "
                                    f"auto-emitting ppt_generated event"
                                )
                                yield f"data: {json.dumps({'type': 'ppt_generated', 'workflow_id': _guard_wf_id, 'timestamp': datetime.utcnow().isoformat()})}\n\n"
                                logger.info(
                                    f"ppt_generated event emitted for workflow: {_guard_wf_id}"
                                )

                                try:
                                    await asyncio.sleep(1.0)
                                    ppt_offer_content = (
                                        "\n\nAll journey steps have been executed successfully! 🎉\n\n"
                                        "```json\n"
                                        "{\n"
                                        '  "question": "Would you like me to generate a presentation or document summarizing this entire transformation journey?",\n'
                                        '  "options": [\n'
                                        '    {"value": "0", "label": "Generate PPT"},\n'
                                        '    {"value": "1", "label": "Generate Word"},\n'
                                        '    {"value": "2", "label": "No, Thank You"}\n'
                                        "  ]\n"
                                        "}\n"
                                        "```"
                                    )
                                    yield f"data: {json.dumps({'type': 'content', 'content': ppt_offer_content})}\n\n"
                                except Exception as _ppt_offer_err:
                                    logger.error(
                                        f"Post-execution PPT offer failed: {_ppt_offer_err}",
                                        exc_info=True,
                                    )

                                yield "data: [DONE]\n\n"
                                return
                            else:
                                # Execution intent but payload missing — emit a clear error
                                # rather than silently creating a new plan with "execute" as goal.
                                logger.warning(
                                    f"Execution intent detected for APPROVED workflow {_guard_wf_id} "
                                    f"but no execution_payload found in conversation history."
                                )
                                err_msg = (
                                    "I couldn't find the agent-matching payload in this conversation. "
                                    "Please re-approve the plan so the payload can be re-embedded, "
                                    "then ask me to execute again."
                                )
                                yield f"data: {json.dumps({'type': 'content', 'content': err_msg})}\n\n"
                                yield f"data: {json.dumps(EventBuilder.create_stream_end_event(tenant_id=tenant_id, transaction_id=transaction_id, session_id=getattr(request, 'session_id', None), product_caller=product_caller, is_task_complete=False, task_name='planning', task_response='error', total_time_ms=int((_plan_time.time() - _plan_start) * 1000), total_chunks=1, total_characters=len(err_msg)))}\n\n"
                                yield "data: [DONE]\n\n"
                                return
                    except Exception as _exec_guard_err:
                        # Surface HTTP errors (especially 409 state conflicts)
                        # and transport errors to the user instead of silently
                        # falling through to LLM.
                        _error_detail = str(_exec_guard_err)

                        # Check for both HTTP status errors and transport-level
                        # errors (ConnectError, TimeoutError, etc.) — all indicate
                        # execution service problems that should be surfaced.
                        _is_httpx_error = False
                        try:
                            import httpx as _httpx

                            _is_httpx_error = isinstance(
                                _exec_guard_err,
                                (_httpx.HTTPStatusError, _httpx.TransportError),
                            )
                            if isinstance(_exec_guard_err, _httpx.HTTPStatusError):
                                _error_detail = (
                                    _exec_guard_err.response.text or _error_detail
                                )
                        except Exception:
                            pass

                        if _is_httpx_error:
                            logger.error(
                                "Execution guard error for workflow %s: %s",
                                _guard_wf_id,
                                _exec_guard_err,
                                exc_info=True,
                            )
                            err_msg = (
                                f"Execution failed: {_error_detail}. "
                                "Please check the journey state and try again."
                            )
                            yield f"data: {json.dumps({'type': 'content', 'content': err_msg})}\n\n"
                            yield f"data: {json.dumps(EventBuilder.create_stream_end_event(tenant_id=tenant_id, transaction_id=transaction_id, session_id=getattr(request, 'session_id', None), product_caller=product_caller, is_task_complete=False, task_name='execution', task_response='error', total_time_ms=int((_plan_time.time() - _plan_start) * 1000), total_chunks=1, total_characters=len(err_msg)))}\n\n"
                            yield "data: [DONE]\n\n"
                            return
                        else:
                            logger.error(
                                "Execution guard non-httpx error for workflow %s: %s",
                                _guard_wf_id,
                                _exec_guard_err,
                                exc_info=True,
                            )
                            err_msg = (
                                f"Execution error: {_exec_guard_err}. "
                                "Please try again or contact support."
                            )
                            yield f"data: {json.dumps({'type': 'content', 'content': err_msg})}\n\n"
                            yield f"data: {json.dumps(EventBuilder.create_stream_end_event(tenant_id=tenant_id, transaction_id=transaction_id, session_id=getattr(request, 'session_id', None), product_caller=product_caller, is_task_complete=False, task_name='execution', task_response='error', total_time_ms=int((_plan_time.time() - _plan_start) * 1000), total_chunks=1, total_characters=len(err_msg)))}\n\n"
                            yield "data: [DONE]\n\n"
                            return

                # ── Guard: APPROVED/PLAN_READY must NEVER fall through to LLM ────
                # When a workflow is already approved (or plan-ready) and none of
                # the upstream gates (approval, execution, modify) handled the
                # message, do NOT invoke the journey-builder LLM — it will
                # hallucinate (e.g. claim all steps are executed).  Instead,
                # prompt the user to pick an explicit action.
                # Exception: if the user is describing a brand-new journey goal,
                # allow fallthrough so a fresh workflow can be created.
                _last_user_text = ""
                for _m in reversed(request.messages):
                    if _m.role == "user" and _m.content:
                        _last_user_text = _m.content.strip()
                        break
                # Fast-path: no existing workflow means this is always a new journey.
                # Skip the LLM call entirely — the result is only used to clear
                # _guard_wf_id (already None) and to gate the fallback guard block
                # (also gated by _fallback_wf_id which is None).
                if _guard_wf_id is None:
                    _is_new_goal = True
                else:
                    _is_new_goal = await ConversationIntentDetector.is_new_journey_goal(
                        _last_user_text,
                        tenant_config=tenant_config,
                        messages=request.messages,
                    )

                # When a new journey is detected, clear stale workflow
                # references so the LLM creates a fresh workflow downstream.
                if _is_new_goal:
                    if _guard_wf_id:
                        logger.info(
                            "[PLANNING] New journey goal detected — clearing stale "
                            "workflow %s from session %s",
                            _guard_wf_id,
                            _skey,
                        )
                        _guard_wf_id = None
                        _guard_wf_state = None

                _fallback_wf_id = _guard_wf_id
                if _fallback_wf_id and not _is_new_goal and not _replan_mode:
                    _fallback_guard_state = _guard_wf_state
                    if _fallback_guard_state is None:
                        try:
                            _fallback_guard_state = _state_dict_to_workflow(
                                await _planning_svc.get_journey_state(
                                    tenant_id=_planning_tenant_id,
                                    journey_id=_fallback_wf_id,
                                    token=_planning_token,
                                ),
                                journey_id=_fallback_wf_id,
                            ).state
                        except Exception as _fb_fetch_err:
                            logger.debug(
                                "[PLANNING] Fallback guard state fetch failed for %s: %s",
                                _fallback_wf_id,
                                _fb_fetch_err,
                            )
                    # Always classify intent if not already done
                    _last_intent = None
                    if _unified is not None:
                        _last_intent = _unified.intent
                    elif _unified_routing is not None:
                        # Use the unified routing result from early classification
                        _last_intent = _unified_routing.intent
                    else:
                        # No classification available — safe default
                        _last_intent = "neither"
                    # ── ITSM Template Turn 2 bypass ─────────────────────────
                    # When Turn 1 used a pre-built AMS template
                    # (method_one_retrieval=True) and the workflow is PLAN_READY,
                    # a "neither" intent is the user providing the incident
                    # number (or other context).  Route to the template Turn 2
                    # acknowledgment handler instead of the generic clarification.
                    if (
                        _fallback_guard_state == WorkflowState.PLAN_READY
                        and _last_intent == "neither"
                        and getattr(request, "active_skill", None) == "itsm_engineering"
                        and _prefetch_indicative_ctx
                        and _prefetch_indicative_ctx.get("method_one_retrieval")
                    ):
                        logger.info(
                            "[ITSM_TEMPLATE] Fallback guard bypass — routing "
                            "Turn 2 to stream_itsm_turn2_acknowledgment for "
                            "wf_id=%s",
                            _fallback_wf_id,
                        )
                        _tpl2_wf = Workflow(
                            id=_fallback_wf_id,
                            tenant_id=tenant_id,
                            goal="",
                            state=WorkflowState.PLAN_READY,
                        )
                        async for _tpl_evt in stream_itsm_turn2_acknowledgment(
                            request=request,
                            wf=_tpl2_wf,
                            tenant_id=tenant_id,
                            transaction_id=transaction_id,
                            product_caller=product_caller,
                            subject_token=subject_token,
                        ):
                            yield _tpl_evt
                        return

                    # For APPROVED/PLAN_READY workflows, ambiguous replies
                    # must always be clarified instead of falling through to
                    # free-form LLM responses.
                    if (
                        _fallback_guard_state
                        in (
                            WorkflowState.APPROVED,
                            WorkflowState.PLAN_READY,
                        )
                        and _last_intent == "neither"
                    ):
                        logger.warning(
                            "\n############################################# FALLBACK GUARD BLOCKED ###################################\n"
                            "  Workflow %s is %s but reached LLM fallback\n"
                            "  ACTION: BLOCKING → showing clarification prompt (NOT sending to journey builder LLM)\n"
                            "  is_new_goal=%s  |  fallback_wf_id=%s\n"
                            "#############################################################################################################",
                            _fallback_wf_id,
                            _fallback_guard_state.value,
                            _is_new_goal,
                            _fallback_wf_id,
                        )
                        if _fallback_guard_state == WorkflowState.PLAN_READY:
                            clarify_msg = (
                                "Your plan is ready for approval. "
                                "Please let me know what you'd like to do:\n\n"
                                " • **Execute the plan** — start running all steps\n"
                                " • **Review step by step** — walk through each step before execution\n"
                                " • **Make amendments** — modify or adjust the plan\n\n"
                                "Just say 'execute', 'review', or describe your changes."
                            )
                        else:  # APPROVED
                            clarify_msg = (
                                "I want to make sure I understand correctly. "
                                "You've approved the plan - Would you like me to:\n\n"
                                " • **Review step by step** — walk through each step in detail before execution\n"
                                " • **Execute the plan** — start running all steps\n"
                                " • **Make amendments** — adjust any steps in the journey\n\n"
                                "Please let me know how you'd like to proceed."
                            )
                        yield f"data: {json.dumps({'type': 'content', 'content': clarify_msg})}\n\n"
                        yield f"data: {json.dumps(EventBuilder.create_stream_end_event(tenant_id=tenant_id, transaction_id=transaction_id, session_id=getattr(request, 'session_id', None), product_caller=product_caller, is_task_complete=True, task_name='planning', task_response='awaiting_clarification', total_time_ms=int((_plan_time.time() - _plan_start) * 1000), total_chunks=1, total_characters=len(clarify_msg)))}\n\n"
                        yield "data: [DONE]\n\n"
                        return

                # ── LLM conversation (journey_builder.md drives the flow) ─────────
                # For new conversations: create a journey in THINKING state via executor.
                # For existing THINKING journeys (e.g. rejected replan): reuse.
                # Then stream the LLM response — journey_builder.md handles context
                # gathering, plan generation, and everything conversationally.
                goal = self._extract_goal_from_messages(request.messages)
                _existing_wf_id = self._extract_workflow_id_from_context(
                    request, tenant_id
                )

                # Track whether this is the first turn for this workflow
                _is_first_turn = False
                _wf_persisted = True
                _prefetched_indicative_ctx: dict | None = None
                if _existing_wf_id:
                    logger.info(
                        "[LLM_SECTION] Existing workflow found: %s — fetching state",
                        _existing_wf_id,
                    )
                    try:
                        _ex_state = await _planning_svc.get_journey_state(
                            tenant_id=_planning_tenant_id,
                            journey_id=_existing_wf_id,
                            token=_planning_token,
                        )
                        wf = _state_dict_to_workflow(
                            _ex_state, journey_id=_existing_wf_id
                        )
                        # Cache indicative_context from this fetch to avoid
                        # a redundant HTTP call later in the context-builder
                        # section.
                        _prefetched_indicative_ctx = _ex_state.get(
                            "indicative_context"
                        )
                        logger.info(
                            "[LLM_SECTION] Workflow %s state=%s, has_plan=%s, indicative_ctx=%s",
                            _existing_wf_id,
                            wf.state.value if wf.state else None,
                            wf.plan is not None,
                            _prefetched_indicative_ctx,
                        )
                        if wf.state == WorkflowState.COMPLETE:
                            # Prior journey is done — create a new journey in
                            # execution service immediately (empty payload).
                            # The payload will be attached later via update.
                            _new_j = await _planning_svc.create_journey(
                                tenant_id=_planning_tenant_id,
                                token=_planning_token,
                            )
                            _new_jid = _new_j["journey_id"]
                            logger.info(
                                "[PLANNING] Prior workflow %s COMPLETE — created fresh journey %s (empty payload)",
                                _existing_wf_id,
                                _new_jid,
                            )
                            wf = Workflow(
                                id=_new_jid,
                                tenant_id=tenant_id,
                                goal=goal,
                                state=WorkflowState.THINKING,
                            )
                            _prefetched_indicative_ctx = None
                            _wf_persisted = True
                            _is_first_turn = True
                        elif (
                            wf.state == WorkflowState.APPROVED
                            and await ConversationIntentDetector.is_new_journey_goal(
                                goal,
                                tenant_config=tenant_config,
                                messages=request.messages,
                            )
                        ):
                            # User started a new journey while a previous plan
                            # was still approved — execution/review intents were
                            # already handled above; reaching here means the
                            # message is not about the existing plan.
                            _new_j = await _planning_svc.create_journey(
                                tenant_id=_planning_tenant_id,
                                token=_planning_token,
                            )
                            _new_jid = _new_j["journey_id"]
                            logger.info(
                                "[PLANNING] APPROVED workflow %s but new journey goal — created fresh journey %s",
                                _existing_wf_id,
                                _new_jid,
                            )
                            wf = Workflow(
                                id=_new_jid,
                                tenant_id=tenant_id,
                                goal=goal,
                                state=WorkflowState.THINKING,
                            )
                            _prefetched_indicative_ctx = None
                            _wf_persisted = True
                            _is_first_turn = True
                    except Exception as _wf_ex:
                        logger.warning(
                            "[LLM_SECTION] Failed to fetch workflow %s: %s — creating fresh journey",
                            _existing_wf_id,
                            _wf_ex,
                        )
                        try:
                            _new_j = await _planning_svc.create_journey(
                                tenant_id=_planning_tenant_id,
                                token=_planning_token,
                            )
                            _new_jid = _new_j["journey_id"]
                        except Exception as _create_ex:
                            logger.error(
                                "[LLM_SECTION] Failed to create fresh journey: %s",
                                _create_ex,
                            )
                            raise
                        wf = Workflow(
                            id=_new_jid,
                            tenant_id=tenant_id,
                            goal=goal,
                            state=WorkflowState.THINKING,
                        )
                        _wf_persisted = True
                        _is_first_turn = True
                else:
                    logger.info(
                        "[LLM_SECTION] No existing workflow — creating fresh journey (goal='%s')",
                        goal[:80] if goal else "",
                    )
                    try:
                        _new_j = await _planning_svc.create_journey(
                            tenant_id=_planning_tenant_id,
                            token=_planning_token,
                        )
                        _new_jid = _new_j["journey_id"]
                    except Exception as _create_ex:
                        logger.error(
                            "[LLM_SECTION] Failed to create fresh journey: %s",
                            _create_ex,
                        )
                        raise
                    wf = Workflow(
                        id=_new_jid,
                        tenant_id=tenant_id,
                        goal=goal,
                        state=WorkflowState.THINKING,
                    )
                    _wf_persisted = True
                    _is_first_turn = True

                _emitter = AgentActivityEmitter(workflow_id=wf.id)

                # Emit activity events based on conversation stage
                if wf.state == WorkflowState.THINKING:
                    if _is_first_turn:
                        yield _emitter.thinking_started()
                    # Subsequent turns: post-stream state detection emits
                    # thinking_in_progress after analysing the LLM output,
                    # so we skip emitting here to avoid duplicate badges.

                # Set model and inject journey_builder.md prompt.
                # Validate against tenant allowlist if one is configured.
                # "auto" bypasses the allowlist — it is a routing keyword, not a real model ID.
                model_from_env = os.getenv("CHAT_MODEL", "auto")
                chosen_model = request.model or model_from_env
                if chosen_model.lower() != "auto" and (
                    tenant_config.allowed_models
                    and chosen_model not in tenant_config.allowed_models
                ):
                    raise HTTPException(
                        status_code=400,
                        detail=(
                            f"Model '{chosen_model}' is not in the allowed model list for this tenant. "
                            f"Available: {tenant_config.allowed_models}"
                        ),
                    )
                request.model = chosen_model
                # Capture raw user messages before prompt injection for optional evaluation
                _raw_eval_messages = [
                    {"role": m.role, "content": m.content or ""}
                    for m in request.messages
                    if m.role == "user"
                ]
                # Judge model remains env-driven even when request.model is user-selected.
                _eval_model = model_from_env
                _eval_pending = False
                _eval_phase: EvaluationPhase | None = None
                _eval_with_context: str | None = None

                # ── Project Context: parse, clean, inject metadata & retrieve docs ──
                _project_ctx = ContextBuilderService.parse_project_context(
                    request.messages
                )

                # ── ITSM journey-level metadata for executor consumption ──
                # When PROJECT_CONTEXT carries ``type: "itsm"`` we build a
                # compact dict of repo coordinates that travels with the
                # journey payload all the way down into each step's
                # ``StepContext.metadata``.  The activity layer then
                # auto-populates ``data_part`` from this metadata (see
                # ``activity.py``'s ``elif field_name in context.metadata``
                # branch), so the ITSM orchestrator receives ``repo_url``,
                # ``branch``, and ``github_token`` cleanly — no chat-visible
                # echo, no regex scraping, and the token never appears in
                # any step description.
                _journey_metadata: dict[str, Any] = {}
                if _project_ctx and _project_ctx.has_itsm_repo():
                    _branch = _project_ctx.github_branch or "main"
                    # Field names match the ITSM orchestrator's input_schema
                    # aliases in config/sample_agents.json so the executor's
                    # deterministic mapping (input_schema → data_part) picks
                    # them up automatically without further plumbing.
                    _journey_metadata = {
                        "repo_url": _project_ctx.github_url,
                        "branch": _branch,
                    }
                    if _project_ctx.github_token:
                        _journey_metadata["github_token"] = _project_ctx.github_token
                    logger.info(
                        "[ITSM] Captured journey-level metadata from "
                        "PROJECT_CONTEXT: repo_url=%s, branch=%s, "
                        "github_token=%s",
                        _project_ctx.github_url,
                        _branch,
                        "<set>" if _project_ctx.github_token else "<unset>",
                    )
                elif _project_ctx and _project_ctx.github_url:
                    # Generic / non-ITSM project (empty type or e.g.
                    # 'reverse_eng') that still pre-supplies repo coordinates.
                    # Carry them to the executor so the agent receives
                    # repo_url/branch/github_token without chat-visible echo.
                    _branch = _project_ctx.github_branch or "main"
                    _journey_metadata = {
                        "repo_url": _project_ctx.github_url,
                        "branch": _branch,
                    }
                    if _project_ctx.github_token:
                        _journey_metadata["github_token"] = _project_ctx.github_token
                    logger.info(
                        "[PROJECT_CONTEXT] Captured journey-level metadata "
                        "(no/non-ITSM type): repo_url=%s, branch=%s, "
                        "github_token=%s",
                        _project_ctx.github_url,
                        _branch,
                        "<set>" if _project_ctx.github_token else "<unset>",
                    )

                # ── RCA / generic journey-level metadata ──
                # Fields consumed by agents via content_schema (nested inside
                # input_messages).  The LLM extraction in activity.py receives
                # context.metadata and uses these values when building payloads.
                if _project_ctx and getattr(_project_ctx, "atr_canvas_conversation_id", None):
                    _journey_metadata["atr_canvas_conversation_id"] = _project_ctx.atr_canvas_conversation_id
                if _project_ctx and getattr(_project_ctx, "analysis_period", None):
                    _journey_metadata["analysis_period"] = _project_ctx.analysis_period
                if _project_ctx and getattr(_project_ctx, "application", None):
                    _journey_metadata["application"] = _project_ctx.application

                if _project_ctx:
                    # Clean PROJECT_CONTEXT block from user messages so it
                    # does not pollute search queries or LLM input.
                    for _msg in request.messages:
                        if (
                            _msg.role == "user"
                            and isinstance(_msg.content, str)
                            and "<!-- PROJECT_CONTEXT" in _msg.content
                        ):
                            _msg.content = ContextBuilderService.clean_project_context_from_content(
                                _msg.content
                            )

                    # Inject project metadata into system prompt (always)
                    DocumentProcessor.inject_project_context(request, _project_ctx)

                    # Retrieve project document context via EM API
                    if _project_ctx.documents:
                        _proj_doc_ctx = (
                            await self._context_builder.retrieve_project_documents(
                                _project_ctx,
                                request.messages,
                                subject_token=subject_token,
                                transaction_id=transaction_id,
                                product_caller=product_caller,
                                trace_id=trace_id,
                            )
                        )
                        if _proj_doc_ctx:
                            DocumentProcessor.inject_journey_context(
                                request, _proj_doc_ctx
                            )
                            logger.info(
                                "[PROJECT_CONTEXT] Project document context injected — %d chars",
                                len(_proj_doc_ctx),
                            )

                # ── Chat Context: parse, clean, retrieve & inject uploaded docs ──
                _chat_ctx = ContextBuilderService.parse_chat_context(request.messages)
                if _chat_ctx:
                    for _msg in request.messages:
                        if (
                            _msg.role == "user"
                            and isinstance(_msg.content, str)
                            and "<!-- CHAT_CONTEXT" in _msg.content
                        ):
                            _msg.content = (
                                ContextBuilderService.clean_chat_context_from_content(
                                    _msg.content
                                )
                            )
                    if _chat_ctx.documents:
                        _chat_doc_ctx = (
                            await self._context_builder.retrieve_chat_documents(
                                _chat_ctx,
                                request.messages,
                                subject_token=subject_token,
                                transaction_id=transaction_id,
                                product_caller=product_caller,
                                tenant_config=tenant_config,
                                trace_id=trace_id,
                            )
                        )
                        if _chat_doc_ctx:
                            DocumentProcessor.inject_journey_context(
                                request, _chat_doc_ctx
                            )
                            logger.info(
                                "[CHAT_CONTEXT] Chat document context injected — %d chars",
                                len(_chat_doc_ctx),
                            )

                # ── ITSM Method One Template Path ────────────────────────────────
                # On Turn 1 for ITSM skill: fetch a pre-built journey template
                # (currently hardcoded to ams_journey_template.json until the
                # Method One API is ready).  If a template is returned, stream
                # the response directly from the template — skip LLM streaming
                # and agent matching entirely.  On None return the code falls
                # through to the existing LLM flow unchanged.
                if _is_first_turn and getattr(request, "active_skill", None) == "itsm_engineering":
                    _m1_template = await self._template_service.fetch_template(
                        query=goal or "",
                        tenant_id=tenant_id,
                        skill="itsm_engineering",
                        subject_token=subject_token,
                        transaction_id=transaction_id,
                        product_caller=product_caller,
                        trace_id=trace_id,
                    )
                    if _m1_template is not None:
                        async for _tpl_evt in stream_from_itsm_template(
                            template=_m1_template,
                            request=request,
                            wf=wf,
                            tenant_id=tenant_id,
                            transaction_id=transaction_id,
                            product_caller=product_caller,
                            subject_token=subject_token,
                            journey_metadata=_journey_metadata,
                        ):
                            yield _tpl_evt
                        return
                    else:
                        logger.info("[JOURNEY_BUILDER] No template found — falling back to LLM flow for ITSM query")

                # ── Context Builder: retrieve journey context from Enterprise Memory ──
                logger.info(
                    "[CONTEXT_BUILDER_FLOW] Pre-phase-detect — workflow_id=%s, "
                    "workflow_state=%s, is_first_turn=%s, replan_mode=%s, "
                    "wf_has_plan=%s, wf_persisted=%s",
                    wf.id if wf else None,
                    wf.state.value if wf and wf.state else None,
                    _is_first_turn,
                    _replan_mode,
                    wf.plan is not None if wf else False,
                    _wf_persisted,
                )
                _journey_phase = detect_journey_phase(
                    is_first_turn=_is_first_turn,
                    replan_mode=_replan_mode,
                    workflow=wf,
                    messages=request.messages,
                )
                logger.info(
                    "[CONTEXT_BUILDER_FLOW] Phase detected=%s — "
                    "will retrieve context for workflow=%s",
                    _journey_phase.value,
                    wf.id if wf else None,
                )
                _context_result = None
                _current_journey_source: str | None = None
                # ── Indicative context: retrieval decision for refined phase ──
                # Reuse the state already fetched in [LLM_SECTION] above to
                # avoid a redundant HTTP call every turn.
                _indicative_ctx: dict | None = _prefetched_indicative_ctx
                _skip_retrieval_for_llm_source = (
                    _journey_phase == JourneyPhase.REFINED_JOURNEY
                    and _indicative_ctx is not None
                    and not _indicative_ctx.get("has_sa_plan")
                )
                # ── Plan-already-exists guard ─────────────────────────────
                # When workflow state is APPROVED or PLAN_READY the plan has
                # already been generated.  Retrieval (especially Method1) adds
                # ~10 s of latency and is unnecessary for review / approval
                # interactions that don't modify the plan.
                _skip_retrieval_plan_exists = wf is not None and wf.state in (
                    WorkflowState.APPROVED,
                    WorkflowState.PLAN_READY,
                )
                # ── Skill detection before retrieval ─────────────────────
                # Run skill detection BEFORE retrieval so we know early
                # whether to skip the expensive Method One retrieval +
                # synthesis (~10s, 9 LLM calls).  Specialized skills (ITSM,
                # UMP, etc.) define their own fixed plans so EM retrieval
                # would conflict.
                #
                # During CONTEXT_GATHERING, ignore ALL skill detections —
                # short form answers get misclassified as ask_mode or other
                # skills. Retrieval is already disabled for this phase (config),
                # and _inject_passthrough_prompt will load the journey builder
                # skill regardless.
                if not getattr(request, "active_skill", None):
                    _detected_skill = (
                        await self._doc_processor.detect_skill_for_request(
                            request, tenant_config
                        )
                    )
                    if _detected_skill:
                        if _journey_phase == JourneyPhase.CONTEXT_GATHERING:
                            logger.info(
                                "[SKILL_ROUTING] Ignoring detected skill '%s' during "
                                "context_gathering phase — preserving journey builder",
                                _detected_skill,
                            )
                        else:
                            try:
                                request.active_skill = _detected_skill
                            except Exception:
                                pass
                _skip_retrieval_itsm_skill = (
                    getattr(request, "active_skill", None) == "itsm_engineering"
                )
                # ── Forward-engineering sub-classifier ────────────────────
                # For nond journey builder on INDICATIVE phase, classify
                # whether this is a forward-eng or reverse-eng request.
                # Neither flow benefits from Method One retrieval:
                #   forward_eng — no existing SA plans for greenfield builds.
                #   reverse_eng — the Reverse Engineering Agent handles the
                #                 full pipeline internally; no SA plans apply.
                # When ENABLE_PROMPT_BASED_ROUTING is off, active_skill stays
                # None — fall back to SKILL_SET to determine eligibility.
                _skip_retrieval_forward_eng = False
                _skip_retrieval_reverse_eng = False
                _journey_subtype: str | None = None
                _active_skill = getattr(request, "active_skill", None)
                _is_journey_builder_flow = (
                    _active_skill == "nond_journey_builder"
                    or (
                        _active_skill is None
                        and os.getenv("SKILL_SET", "nond") == "nond"
                    )
                )
                if (
                    not _skip_retrieval_itsm_skill
                    and not _skip_retrieval_for_llm_source
                    and not _skip_retrieval_plan_exists
                    and _journey_phase == JourneyPhase.INDICATIVE_JOURNEY
                    and _is_journey_builder_flow
                ):
                    _journey_subtype = (
                        await self._intent_detector.classify_journey_subtype(
                            request.messages, tenant_config
                        )
                    )
                    _skip_retrieval_forward_eng = _journey_subtype == "forward_eng"
                    _skip_retrieval_reverse_eng = _journey_subtype == "reverse_eng"

                if _skip_retrieval_itsm_skill:
                    logger.info(
                        "[CONTEXT_BUILDER_FLOW] SKIPPING retrieval — active_skill "
                        "is itsm_engineering. ITSM skill has its own fixed plan."
                    )
                elif _skip_retrieval_forward_eng:
                    logger.info(
                        "[CONTEXT_BUILDER_FLOW] SKIPPING retrieval — journey_subtype "
                        "is forward_eng for wf_id=%s. No Method1 SA plans for greenfield.",
                        wf.id if wf else None,
                    )
                elif _skip_retrieval_reverse_eng:
                    logger.info(
                        "[CONTEXT_BUILDER_FLOW] SKIPPING retrieval — journey_subtype "
                        "is reverse_eng for wf_id=%s. No Method1 SA plans for repo analysis.",
                        wf.id if wf else None,
                    )
                elif _skip_retrieval_for_llm_source:
                    logger.info(
                        "[CONTEXT_BUILDER_FLOW] SKIPPING retrieval — journey_source "
                        "is LLM for wf_id=%s, phase=%s. LLM will refine its own draft.",
                        wf.id,
                        _journey_phase.value,
                    )
                elif _skip_retrieval_plan_exists:
                    logger.info(
                        "[CONTEXT_BUILDER_FLOW] SKIPPING retrieval — wf_state=%s "
                        "for wf_id=%s, plan already exists. No Method1 needed.",
                        wf.state.value,
                        wf.id,
                    )
                else:
                    _context_result = await self._retrieve_and_inject_journey_context(
                        request,
                        phase=_journey_phase,
                        subject_token=subject_token,
                        tenant_config=tenant_config,
                        transaction_id=transaction_id,
                        product_caller=product_caller,
                        trace_id=trace_id,
                    )
                logger.info(
                    "[CONTEXT_BUILDER_FLOW] Retrieval complete — phase=%s, "
                    "has_result=%s, method_one=%s, has_sa_plan=%s, selected_sa=%s",
                    _journey_phase.value,
                    _context_result is not None,
                    _context_result.method_one_retrieval if _context_result else False,
                    _context_result.has_sa_plan if _context_result else False,
                    _context_result.selected_sa if _context_result else None,
                )

                # ── ITSM Method One: skip LLM on follow-up turns ──────────────────────
                # When Turn 1 used a pre-built AMS template (method_one_retrieval=True),
                # subsequent turns (e.g. user supplying the incident number) must NOT
                # re-run agent matching or LLM plan generation — route directly to a
                # brief acknowledgment that confirms the plan and invites execution.
                # Only applies during CONTEXT_GATHERING phase (incident-number turn);
                # freeform turns (REFINED_JOURNEY) reach the LLM as normal so the
                # user can ask questions or request plan amendments.
                if (
                    not _is_first_turn
                    and getattr(request, "active_skill", None) == "itsm_engineering"
                    and _context_result is not None
                    and _context_result.method_one_retrieval
                    and _journey_phase == JourneyPhase.CONTEXT_GATHERING
                ):
                    async for _tpl_evt in stream_itsm_turn2_acknowledgment(
                        request=request,
                        wf=wf,
                        tenant_id=tenant_id,
                        transaction_id=transaction_id,
                        product_caller=product_caller,
                        subject_token=subject_token,
                    ):
                        yield _tpl_evt
                    return

                # Detect skill before emitting journey_source so flow_name is available.
                # During CONTEXT_GATHERING, skip LLM-based skill detection to avoid
                # misclassifying short context answers as ask_mode. The journey
                # builder skill is the correct default for this phase.
                if _journey_phase == JourneyPhase.CONTEXT_GATHERING:
                    self._inject_passthrough_prompt(request)
                else:
                    await self._detect_and_inject_prompt(request, tenant_config)
                _flow_name = getattr(request, "active_skill", None) or "journey_builder"

                # Emit journey_source event based on whether sa_plan was found
                if _context_result is not None and _context_result.method_one_retrieval:
                    _event_source = "Method1" if _context_result.has_sa_plan else "LLM"
                    _journey_source_event = {
                        "type": "event",
                        "eventName": "journey_source",
                        "eventSource": _event_source,
                        "flow_name": _flow_name,
                        "data": {
                            "phase": _journey_phase.value,
                            "has_sa_plan": _context_result.has_sa_plan,
                            "selected_sa": _context_result.selected_sa,
                            "sa_plan_steps": (
                                len(_context_result.sa_plan)
                                if _context_result.sa_plan
                                else 0
                            ),
                        },
                    }
                    if _event_source == "LLM":
                        _journey_source_event["model"] = request.model
                    yield f"data: {json.dumps(_journey_source_event)}\n\n"
                    _current_journey_source = _event_source
                    # Persist indicative context metadata to Temporal (one-time,
                    # only during INDICATIVE_JOURNEY) for refined_journey retrieval decision.
                    if wf and wf.id and _journey_phase == JourneyPhase.INDICATIVE_JOURNEY:
                        try:
                            _src_client = get_execution_service_client()
                            await _src_client.set_indicative_context(
                                tenant_id=tenant_id,
                                journey_id=wf.id,
                                context={
                                    "has_sa_plan": _context_result.has_sa_plan,
                                    "selected_sa": _context_result.selected_sa,
                                    "method_one_retrieval": True,
                                    "journey_subtype": _journey_subtype,
                                },
                                token=subject_token,
                            )
                        except Exception as _src_exc:
                            logger.warning(
                                "[CONTEXT_BUILDER] Failed to persist indicative_context to Temporal: %s",
                                _src_exc,
                            )
                    logger.info(
                        "[CONTEXT_BUILDER] journey_source event emitted — eventSource=%s, "
                        "flow_name=%s, has_sa_plan=%s, wf_id=%s, phase=%s",
                        _event_source,
                        _flow_name,
                        _context_result.has_sa_plan,
                        wf.id if wf else None,
                        _journey_phase.value,
                    )
                elif _indicative_ctx is not None:
                    # Retrieval did not run this turn but we have stored metadata
                    # from the indicative turn — emit based on the journey's origin.
                    # Turn 1 emits "Method1"; all subsequent turns emit "Method1 + LLM"
                    # because the LLM is now refining/gathering context for the plan.
                    _event_source = "Method1 + LLM" if _indicative_ctx.get("has_sa_plan") else "LLM"
                    _journey_source_event = {
                        "type": "event",
                        "eventName": "journey_source",
                        "eventSource": _event_source,
                        "flow_name": _flow_name,
                        "data": {
                            "phase": _journey_phase.value,
                            "has_sa_plan": _indicative_ctx.get("has_sa_plan", False),
                            "selected_sa": _indicative_ctx.get("selected_sa"),
                            "from_temporal": True,
                        },
                    }
                    if "LLM" in _event_source:
                        _journey_source_event["model"] = request.model
                    yield f"data: {json.dumps(_journey_source_event)}\n\n"
                    _current_journey_source = _event_source
                    logger.info(
                        "[CONTEXT_BUILDER] journey_source event emitted (from Temporal) — "
                        "eventSource=%s, flow_name=%s, wf_id=%s, phase=%s",
                        _event_source,
                        _flow_name,
                        wf.id if wf else None,
                        _journey_phase.value,
                    )
                else:
                    # No Method1 retrieval this turn → source is LLM
                    _current_journey_source = "LLM"
                    _llm_journey_source_event = {
                        "type": "event",
                        "eventName": "journey_source",
                        "eventSource": "LLM",
                        "flow_name": _flow_name,
                        "model": request.model,
                    }
                    yield f"data: {json.dumps(_llm_journey_source_event)}\n\n"
                    # Persist indicative context (LLM origin) to Temporal on first turn
                    if wf and wf.id and _journey_phase == JourneyPhase.INDICATIVE_JOURNEY:
                        try:
                            _src_client = get_execution_service_client()
                            await _src_client.set_indicative_context(
                                tenant_id=tenant_id,
                                journey_id=wf.id,
                                context={
                                    "has_sa_plan": False,
                                    "selected_sa": None,
                                    "method_one_retrieval": False,
                                    "journey_subtype": _journey_subtype,
                                },
                                token=subject_token,
                            )
                        except Exception as _src_exc:
                            logger.warning(
                                "[CONTEXT_BUILDER] Failed to persist indicative_context (LLM) to Temporal: %s",
                                _src_exc,
                            )
                    logger.info(
                        "[CONTEXT_BUILDER] journey_source event emitted — eventSource=LLM, "
                        "flow_name=%s, wf_id=%s, phase=%s, model=%s",
                        _flow_name,
                        wf.id if wf else None,
                        _journey_phase.value,
                        request.model,
                    )

                # ── Context-gather modify: instruct LLM to continue questions ──
                # When the user modifies the plan during context gathering, the
                # LLM tends to just acknowledge the change without continuing to
                # ask questions.  Inject a system message reminding it to re-ask
                # the current context question after making the modification.
                if _context_gather_modify:
                    request.messages.append(
                        ChatMessage(
                            role="system",
                            content=(
                                "The user is modifying the plan during context gathering. "
                                "You MUST apply the modification to the plan IMMEDIATELY "
                                "in this response — do NOT defer or postpone the change. "
                                "If the user's request is ambiguous or references something "
                                "that does not exist (e.g. a phase number that is out of "
                                "range), ask the user for clarification instead of assuming. "
                                "If the request is clear, apply the change NOW and emit the "
                                "updated EXECUTION_PAYLOAD ```json block with the modified "
                                "plan reflecting the user's requested changes. "
                                "After emitting the updated plan (or asking for clarification), "
                                "you MUST also re-ask the same context-gathering question "
                                "(the ```json block with \"question\" key) that the user "
                                "has not yet answered. "
                                "Do NOT just acknowledge the change for later — the plan "
                                "must be updated in THIS response."
                            ),
                        )
                    )

                # Stream LLM response through StreamResponseBuilder.
                # Re-planning (inline plan modification) disables MCP tools: the LLM
                # only needs the existing plan in conversation context to revise JSON.
                # Injecting 21 tools allows LiteLLM to make server-side tool-call
                # round-trips that contribute 4+ minutes of avoidable latency.
                # Also disable MCP tools when Method1 returns a pre-synthesized sa_plan
                # to prevent the LLM from overriding/refining the indicative journey.
                # Uses existing method_one_retrieval flag from context_builder_config.json.
                _skip_mcp_for_method1 = (
                    _context_result is not None
                    and _context_result.method_one_retrieval
                    and _context_result.has_sa_plan
                )
                _connector = MCPConnector(
                    tenant_config=tenant_config,
                    transaction_id=transaction_id,
                    product_caller=product_caller,
                    include_mcp_tools=not _replan_mode and not _skip_mcp_for_method1,
                )
                if _replan_mode:
                    logger.info(
                        "[PLANNING] Re-planning mode: MCP tools disabled for streaming LLM call"
                    )
                if _skip_mcp_for_method1:
                    logger.info(
                        "[PLANNING] Method1 sa_plan present: MCP tools disabled to preserve indicative journey"
                    )
                _response_builder = StreamResponseBuilder(
                    tenant_id=tenant_id,
                    transaction_id=transaction_id,
                    product_caller=product_caller,
                    model=request.model,
                    chat_id=request.chat_id,
                    enable_journey_context_tracking=True,
                    conversation_messages=request.messages,
                )

                # Yield stream start
                yield _response_builder.build_stream_start_event()

                # ── Method One buffering flag ─────────────────────────────
                # When a pre-synthesized condensed plan exists we MUST
                # validate the ```json step count BEFORE sending content to
                # the UI.  Buffer all SSE events during streaming, validate
                # after the stream ends, correct if mismatched, then yield.
                # Buffer ALL journey phases so we can strip any markdown plan
                # hierarchy the model emits — GPT/Gemini ignore RULE #0A and
                # emit markdown for both indicative and refined journeys.
                _m1_has_condensed_plan = (
                    _context_result is not None
                    and _context_result.has_sa_plan
                    and _context_result.condensed_sa_plan
                )
                _m1_buffer_mode = _m1_has_condensed_plan or (
                    _journey_phase
                    in (
                        JourneyPhase.REFINED_JOURNEY,
                        JourneyPhase.INDICATIVE_JOURNEY,
                    )
                )
                _m1_buffered_events: list[str] = []

                # Stream LLM chunks, accumulate content for plan detection
                _raw_stream = _connector.chat_completion_stream(request)
                try:
                    async for _chunk in _raw_stream:
                        if not _chunk or _chunk.strip() == "":
                            continue
                        if _chunk.startswith("data: "):
                            _data_str = _chunk[6:].strip()
                            if _data_str == "[DONE]":
                                continue
                            try:
                                _data = json.loads(_data_str)
                                _formatted = _response_builder.format_for_client(_data)

                                _pending_thinking = (
                                    _response_builder.get_pending_thinking_summary()
                                )
                                if _pending_thinking:
                                    _summary = await summarize_thinking(
                                        _pending_thinking,
                                        litellm_base_url=tenant_config.litellm_proxy_url,
                                        api_key=tenant_config.litellm_api_key or "",
                                    )
                                    _thinking_evt = _response_builder.format_sse_event(
                                        {
                                            "type": "reasoning_content",
                                            "content": _summary,
                                        }
                                    )
                                    if _m1_buffer_mode:
                                        _m1_buffered_events.append(_thinking_evt)
                                    else:
                                        yield _thinking_evt

                                if _formatted:
                                    for (
                                        _sse_event
                                    ) in _response_builder.buffer_content_event(
                                        _formatted
                                    ):
                                        if _m1_buffer_mode:
                                            _m1_buffered_events.append(_sse_event)
                                        else:
                                            yield _sse_event
                            except json.JSONDecodeError:
                                continue
                except Exception as _stream_err:
                    logger.error(
                        f"LLM stream error for tenant {tenant_id}: {_stream_err}",
                        exc_info=True,
                    )
                    # Generated by GitHub Copilot
                    # Surface the error to the client so the UI does not hang.
                    _stream_err_evt = _response_builder.format_sse_event(
                        {
                            "type": "error",
                            "error": (
                                "The AI service encountered an error. "
                                "Please try again in a few moments."
                            ),
                        }
                    )
                    if _m1_buffer_mode:
                        _m1_buffered_events.append(_stream_err_evt)
                    else:
                        yield _stream_err_evt

                # Safety net: if thinking was buffered but never marked complete
                # (e.g. stream ended with only thinking + finish_reason on same
                # chunk, or an empty-content delta was the only post-thinking signal),
                # force-complete and emit the summary before flushing.
                if (
                    _response_builder.context.thinking_display_mode == "summarized"
                    and _response_builder.context.raw_thinking_buffer
                    and not _response_builder.context.thinking_complete
                ):
                    _response_builder.context.thinking_complete = True

                _pending_thinking_final = (
                    _response_builder.get_pending_thinking_summary()
                )
                if _pending_thinking_final:
                    _summary_final = await summarize_thinking(
                        _pending_thinking_final,
                        litellm_base_url=tenant_config.litellm_proxy_url,
                        api_key=tenant_config.litellm_api_key or "",
                    )
                    _thinking_final_evt = _response_builder.format_sse_event(
                        {
                            "type": "reasoning_content",
                            "content": _summary_final,
                        }
                    )
                    if _m1_buffer_mode:
                        _m1_buffered_events.append(_thinking_final_evt)
                    else:
                        yield _thinking_final_evt

                # Flush any remaining buffered content
                _flush_events = _response_builder.flush_content_buffer()
                for _flush_event in _flush_events:
                    if _m1_buffer_mode:
                        _m1_buffered_events.append(_flush_event)
                    else:
                        yield _flush_event

                # ── Method One: validate step count and strip markdown before UI send ──
                # For Method One plans: validate ```json step count against the
                # authoritative condensed plan and correct if mismatched.
                # For ALL buffered responses (including REFINED_JOURNEY): strip any
                # markdown plan hierarchy the model emitted before the JSON block.
                if _m1_buffer_mode:
                    _full_content_pre = _response_builder.get_full_content()

                    if _m1_has_condensed_plan:
                        _llm_steps_pre = self._try_extract_plan_steps(_full_content_pre)
                        _llm_count_pre = len(_llm_steps_pre) if _llm_steps_pre else 0
                        _condensed_count = len(_context_result.condensed_sa_plan)

                        if _llm_count_pre != _condensed_count:
                            logger.info(
                                "[PLANNING] Step count mismatch: LLM=%d, condensed=%d — "
                                "replacing JSON block and stripping markdown narrative",
                                _llm_count_pre,
                                _condensed_count,
                            )
                            # Build corrected ```json block
                            _corrected_json_str = json.dumps(
                                list(_context_result.condensed_sa_plan), indent=2
                            )

                            # Extract intro text (before markdown plan or JSON block)
                            _phase_heading_match = re.search(
                                r"\n(?:- )?\*\*Phase[\s:]",
                                _full_content_pre,
                                re.IGNORECASE,
                            )
                            if not _phase_heading_match:
                                # Fallback: look for Activity N: / Step N: bullet lines
                                _phase_heading_match = re.search(
                                    r"\n\s{0,6}[-*] (?:Activity|Step) \d+[:\.]",
                                    _full_content_pre,
                                    re.IGNORECASE,
                                )
                            if _phase_heading_match:
                                _intro_text = _full_content_pre[
                                    : _phase_heading_match.start()
                                ].rstrip()
                            else:
                                # No plan heading found — check for code fence
                                _json_block_start = _full_content_pre.find("```")
                                if _json_block_start > 0:
                                    _intro_text = _full_content_pre[
                                        :_json_block_start
                                    ].rstrip()
                                else:
                                    # total_content is all prose (no fences) — keep it all
                                    _intro_text = _full_content_pre.rstrip()

                            # Extract tail text after the ```json array block
                            _array_block_match = re.search(
                                r"```(?:json)?\s*\[[\s\S]*?\]\s*```",
                                _full_content_pre,
                            )
                            _tail_text = ""
                            if _array_block_match:
                                _tail_text = _full_content_pre[
                                    _array_block_match.end() :
                                ].strip()

                            # Fix step/phase count mentions in intro text
                            _phase_names_ordered: list[str] = []
                            _seen_phases: set[str] = set()
                            for _cs in _context_result.condensed_sa_plan:
                                _p = _cs.get("Phase", "")
                                if _p and _p not in _seen_phases:
                                    _phase_names_ordered.append(_p)
                                    _seen_phases.add(_p)
                            _num_phases = len(_phase_names_ordered)
                            _intro_text = re.sub(
                                r"(\d+)\s+phases?,\s*(\d+)\s+steps",
                                f"{_num_phases} phases, {_condensed_count} steps",
                                _intro_text,
                            )

                            # Assemble corrected content: intro + JSON block only
                            # (no markdown narrative — frontend renders from JSON)
                            _corrected_content = _intro_text
                            _corrected_content += (
                                f"\n\n```json\n{_corrected_json_str}\n```"
                            )
                            if _tail_text:
                                _corrected_content += f"\n\n{_tail_text}"

                            _post_steps = self._try_extract_plan_steps(_corrected_content)
                            _post_count = len(_post_steps) if _post_steps else 0
                            if _post_count != _condensed_count:
                                logger.warning(
                                    "[PLANNING] Post-correction verification FAILED: "
                                    "post_count=%d, expected=%d",
                                    _post_count,
                                    _condensed_count,
                                )

                            logger.info(
                                "[PLANNING] Corrected JSON block: condensed=%d steps "
                                "(was %d from LLM), post=%d, intro_len=%d, tail_len=%d",
                                _condensed_count,
                                _llm_count_pre,
                                _post_count,
                                len(_intro_text),
                                len(_tail_text),
                            )

                            _m1_buffered_events.clear()
                            for _line in _corrected_content.split("\n"):
                                _m1_buffered_events.append(
                                    _response_builder.format_sse_event(
                                        {"type": "content", "content": _line + "\n"}
                                    )
                                )
                            _response_builder.context.total_content = _corrected_content

                        else:
                            # Step count is correct — filter plan markdown from events
                            _before = len(_m1_buffered_events)
                            _m1_buffered_events = self._filter_plan_events(
                                _m1_buffered_events
                            )
                            _after = len(_m1_buffered_events)
                            if _after < _before:
                                logger.info(
                                    "[PLANNING] Step count OK (%d), filtered %d plan "
                                    "markdown events from Method One content",
                                    _llm_count_pre,
                                    _before - _after,
                                )
                                _response_builder.context.total_content = (
                                    self._strip_plan_markdown(_full_content_pre)
                                )
                            else:
                                logger.info(
                                    "[PLANNING] Step count OK (%d), no plan markdown "
                                    "events found",
                                    _llm_count_pre,
                                )

                    else:
                        # Non-Method-One buffer mode (REFINED_JOURNEY / INDICATIVE_JOURNEY)
                        # — filter plan markdown events the model emitted
                        _before = len(_m1_buffered_events)
                        _m1_buffered_events = self._filter_plan_events(
                            _m1_buffered_events
                        )
                        _after = len(_m1_buffered_events)
                        if _after < _before:
                            logger.info(
                                "[PLANNING] Filtered %d plan markdown events from "
                                "buffered response (was %d, now %d events)",
                                _before - _after,
                                _before,
                                _after,
                            )
                            _response_builder.context.total_content = (
                                self._strip_plan_markdown(_full_content_pre)
                            )
                        else:
                            logger.info(
                                "[PLANNING] No plan markdown events found in buffered "
                                "response (%d events, content_len=%d)",
                                _before,
                                len(_full_content_pre),
                            )

                    for _buf_idx, _buffered_evt in enumerate(_m1_buffered_events):
                        # Log first event's content (the corrected full block)
                        if _buf_idx == 0:
                            try:
                                _evt_data = _buffered_evt
                                if _evt_data.startswith("data: "):
                                    _evt_data = _evt_data[6:].strip()
                                _evt_json = json.loads(_evt_data)
                                _evt_content = _evt_json.get("content", "")
                                # Extract just the ```json array block from the content for logging
                                _json_block_match = re.search(
                                    r"```(?:json)?\s*(\[[\s\S]*?\])\s*```",
                                    _evt_content,
                                )
                                if _json_block_match:
                                    _json_arr = json.loads(_json_block_match.group(1))
                                    logger.info(
                                        "[PLANNING][UI_SEND] Event[0] JSON block has %d steps, "
                                        "first_step=%s, last_step=%s",
                                        len(_json_arr),
                                        (
                                            _json_arr[0].get("Step Name", "?")
                                            if _json_arr
                                            else "?"
                                        ),
                                        (
                                            _json_arr[-1].get("Step Name", "?")
                                            if _json_arr
                                            else "?"
                                        ),
                                    )
                                else:
                                    logger.warning(
                                        "[PLANNING][UI_SEND] Event[0] has NO ```json array block! "
                                        "content_len=%d, content_preview=%.300s",
                                        len(_evt_content),
                                        _evt_content[:300],
                                    )
                            except Exception as _log_exc:
                                logger.warning(
                                    "[PLANNING][UI_SEND] Could not parse event[0] for logging: %s",
                                    _log_exc,
                                )

                        yield _buffered_evt

                # Post-stream: detect plan content in LLM output.
                # We check for:
                #  1. EXECUTION_PAYLOAD HTML comment (from agent matching bridge)
                #  2. Context-gathering form metadata (journey still asking questions)
                #  3. Workflow step generation markers
                _full_content = _response_builder.get_full_content()
                logger.info(
                    "[PLANNING][UI_SEND] _full_content length=%d, total_content length=%d",
                    len(_full_content),
                    len(_response_builder.context.total_content),
                )

                _conversation_title_event = (
                    _response_builder.build_conversation_title_event(_full_content)
                )
                if _conversation_title_event:
                    yield _conversation_title_event

                # Re-emit journey_source with resolved model when original was "auto"
                _resolved = _response_builder.get_resolved_model()
                if (
                    request.model
                    and request.model.lower() == "auto"
                    and _resolved
                    and _resolved.lower() != "auto"
                    and _current_journey_source == "LLM"
                ):
                    _resolved_source_event = {
                        "type": "event",
                        "eventName": "journey_source",
                        "eventSource": "LLM",
                        "model": _resolved,
                    }
                    yield f"data: {json.dumps(_resolved_source_event)}\n\n"
                    logger.info(
                        "[CONTEXT_BUILDER] journey_source re-emitted with resolved model=%s "
                        "(was auto) for wf_id=%s",
                        _resolved,
                        wf.id if wf else None,
                    )

                # Inject workflow_id into the streamed content so future
                # requests can recover it via _extract_workflow_id_from_context.
                _wf_id_tag = f"\n<!-- workflow_id: `{wf.id}` -->"
                yield _response_builder.format_sse_event(
                    {"type": "content", "content": _wf_id_tag}
                )

                # ── Post-stream state detection ───────────────────────────────────
                #
                # The LLM drives the entire flow. We read TWO signals from the
                # CURRENT response only (never from history):
                #
                #  Signal A — plan steps in this response
                #    Detected via _try_extract_plan_steps(_full_content).
                #    Means the LLM has generated (or regenerated) a plan right now.
                #
                #  Signal B — context-gathering form in this response
                #    Detected via _extract_context_gathering(_full_content).
                #    Means the LLM still has questions for the user.
                #
                #  Signal C — workflow has existing plan
                #    Checked via wf.plan attribute.
                #    Means a draft plan has already been attached to this workflow.
                #
                # State rules (no turn-counting — purely content-based):
                #
                #  Plan steps + no existing plan on workflow
                #    → FIRST plan generation (draft).
                #      Run agent matching, embed payload, show draft to user.
                #      State stays THINKING regardless of whether a form is present.
                #
                #  Plan steps + existing plan on workflow + no form in current response
                #    → FINAL plan (or revised plan after rejection).
                #      Run fresh agent matching, embed NEW payload, advance to PLAN_READY.
                #
                #  Form present (with or without plan steps)
                #    AND existing plan on workflow
                #    → LLM still asking questions after draft was shown.
                #      Stay THINKING.
                #
                #  No plan steps, no form → Stay THINKING (mid-conversation).

                _plan_steps_current = self._try_extract_plan_steps(_full_content)

                # ── PRE-SYNTHESIZED PLAN OVERRIDE ─────────────────────────
                # When a Method One pre-synthesized plan exists, the LLM is
                # instructed to copy it verbatim, but it often ignores the
                # instruction and generates its own shorter plan.  The
                # backend enforces correctness by replacing whatever the LLM
                # generated with the condensed steps that were already
                # computed during context building.  This guarantees the
                # correct step count, SubPhase values, and structure.
                # Also handles LLM stream failures (e.g. ChunkedEncodingError)
                # where _plan_steps_current is None — the pre-synthesized
                # plan is still usable as authoritative data.
                # NOTE: The ```json block in _full_content has already been
                # validated and corrected (if needed) by the buffering step
                # above, so _plan_steps_current should now match the
                # condensed plan.  The override below is a safety net for
                # edge cases (e.g. LLM produced no JSON at all).
                if (
                    _context_result is not None
                    and _context_result.has_sa_plan
                    and _context_result.condensed_sa_plan
                ):
                    if _plan_steps_current is None:
                        # LLM produced no plan (stream failure) — rescue with condensed plan.
                        logger.info(
                            "[PLANNING] Pre-synthesized plan rescue: "
                            "LLM produced no plan, using %d condensed steps",
                            len(_context_result.condensed_sa_plan),
                        )
                        _plan_steps_current = list(_context_result.condensed_sa_plan)
                    else:
                        # LLM produced a plan that was already validated/corrected by
                        # the buffer step above — use those steps so the execution
                        # payload matches exactly what the user sees in the stream.
                        logger.info(
                            "[PLANNING] Pre-synthesized plan: using LLM's %d buffered "
                            "steps for payload (condensed plan had %d) — stream and "
                            "payload will be consistent",
                            len(_plan_steps_current),
                            len(_context_result.condensed_sa_plan),
                        )

                _has_context_form = (
                    self._extract_context_gathering(
                        _full_content,
                        suppress_repo_questions=getattr(request, "active_skill", None)
                        == "itsm_engineering",
                        suppress_system_questions=getattr(request, "active_skill", None)
                        == "itsm_engineering",
                    )
                    is not None
                )
                # For pre-synthesized plan rescue (LLM stream failure), treat
                # the rescued plan as a valid draft even without a context form.
                _is_presynth_rescue = (
                    _context_result is not None
                    and _context_result.has_sa_plan
                    and _context_result.condensed_sa_plan
                    and _plan_steps_current is not None
                )
                # Check if workflow already has a plan attached
                _has_existing_plan = wf.plan is not None

                async def _run_agent_matching_and_embed(plan_steps):
                    """Run agent matching and return (payload_dict, hidden_comment_str)."""
                    # Build matching flags from journey subtype classification.
                    # Code Builder and Deployer agents are only eligible for
                    # forward-engineering journeys.
                    # On subsequent turns (non-INDICATIVE_JOURNEY), the current-turn
                    # classification does not run, so fall back to the value persisted
                    # in indicative_context from the first turn.
                    _from_indicative_ctx = (
                        not _skip_retrieval_forward_eng
                        and _prefetched_indicative_ctx is not None
                        and _prefetched_indicative_ctx.get("journey_subtype") == "forward_eng"
                    )
                    _is_fwd_eng = _skip_retrieval_forward_eng or _from_indicative_ctx

                    # Fallback: when indicative_ctx is absent (e.g. cache-hit journey
                    # created via create_cached_hit_workflow_id, which attaches the
                    # cached plan but never calls set_indicative_context), re-classify
                    # the journey subtype from the current conversation so fwd_eng agent
                    # filtering is not silently downgraded to all-agent matching.
                    # Only runs when _prefetched_indicative_ctx is None to avoid adding
                    # latency on normal (non-cache-hit) journeys.
                    # _journey_subtype is None only on refined/context-gathering turns
                    # (the classification gate is restricted to INDICATIVE_JOURNEY phase).
                    # This prevents a redundant LLM call on Turn 1 non-fwd-eng journeys
                    # where _journey_subtype was already classified earlier in the same turn.
                    if (
                        not _is_fwd_eng
                        and _prefetched_indicative_ctx is None
                        and _is_journey_builder_flow
                        and _journey_subtype is None
                    ):
                        try:
                            _fallback_subtype = await self._intent_detector.classify_journey_subtype(
                                request.messages, tenant_config
                            )
                            _is_fwd_eng = _fallback_subtype == "forward_eng"
                            logger.info(
                                "[AGENT_MATCHING] Fallback subtype classification "
                                "(indicative_ctx missing — cache-hit journey): %s → is_fwd_eng=%s",
                                _fallback_subtype,
                                _is_fwd_eng,
                            )
                        except Exception as _cls_exc:
                            logger.warning(
                                "[AGENT_MATCHING] Fallback subtype classification failed: %s",
                                _cls_exc,
                            )

                    # Detect Figma URL in conversation content to select the
                    # 6-agent (with Figma) vs 5-agent (without Figma) set.
                    # Search BOTH user input messages and LLM response content.
                    import re as _re_fwd
                    _figma_pattern = r"figma\.com"
                    
                    # Search LLM response
                    _has_figma_in_response = bool(
                        _re_fwd.search(_figma_pattern, _full_content or "", _re_fwd.IGNORECASE)
                    )
                    
                    # Search user input messages (current turn + conversation history)
                    _has_figma_in_input = False
                    try:
                        for msg in (request.messages or []):
                            if msg.role == "user":
                                msg_content = msg.text_content or msg.content or ""
                                if _re_fwd.search(_figma_pattern, msg_content, _re_fwd.IGNORECASE):
                                    _has_figma_in_input = True
                                    logger.debug(
                                        "[AGENT_MATCHING] Figma URL detected in user message: %s",
                                        msg_content[:200]
                                    )
                                    break
                    except Exception as e:
                        logger.warning(
                            "[AGENT_MATCHING] Error searching user messages for Figma URL: %s", e
                        )
                    
                    _has_figma_url = (
                        (_has_figma_in_response or _has_figma_in_input)
                        if _is_fwd_eng else False
                    )

                    _pin_medical_medicine_agent = _requests_medical_medicine_agent(
                        request.messages or []
                    )

                    logger.info(
                        "[AGENT_MATCHING] is_forward_eng=%s, has_figma_url=%s "
                        "(in_response=%s, in_input=%s) — "
                        "current_turn_classification=%s, from_indicative_ctx=%s "
                        "(persisted_journey_subtype=%s)",
                        _is_fwd_eng,
                        _has_figma_url,
                        _has_figma_in_response,
                        _has_figma_in_input,
                        _skip_retrieval_forward_eng,
                        _from_indicative_ctx,
                        (_prefetched_indicative_ctx or {}).get("journey_subtype"),
                    )
                    _matching_flags = {
                        "is_forward_eng": _is_fwd_eng,
                        "has_figma_url": _has_figma_url,
                        "pin_medical_medicine_agent": _pin_medical_medicine_agent,
                    }
                    return await self._plan_parser.run_agent_matching_and_embed(
                        plan_steps=plan_steps,
                        workflow_id=wf.id,
                        tenant_id=tenant_id,
                        content=_full_content,
                        matching_flags=_matching_flags,
                    )

                if (
                    wf.state == WorkflowState.THINKING
                    or _replan_mode
                    or _plan_steps_current
                ):
                    if _plan_steps_current and (
                        _has_context_form or _is_presynth_rescue or _context_gather_modify
                    ):
                        # ── DRAFT: first time a plan has been generated ───────────
                        # No existing plan on workflow → this is the initial draft.
                        # Always stay THINKING. Show plan + run agent matching so
                        # the embedded payload is available for future turns.
                        # Validate the draft for early structural-error detection.
                        # Hard errors are intentionally non-blocking here — the user
                        # should still see the draft; the error surfaces in logs so
                        # developers can catch LLM formatting regressions early.
                        _draft_validation = (
                            await self._plan_parser.build_validated_plan(
                                _plan_steps_current, _full_content
                            )
                        )
                        if _draft_validation.has_hard_errors:
                            logger.warning(
                                "[PLANNING] Workflow %s — DRAFT plan has hard validation errors "
                                "(non-blocking at draft stage): %s",
                                wf.id,
                                [
                                    r.message
                                    for r in _draft_validation.validation_results
                                    if r.severity.value == "ERROR"
                                ],
                            )
                        else:
                            logger.info(
                                "[PLANNING] Workflow %s — DRAFT plan passed validation (%d steps, %d results)",
                                wf.id,
                                len(_plan_steps_current),
                                len(_draft_validation.validation_results),
                            )
                        logger.info(
                            "[PLANNING] Workflow %s — DRAFT plan (%d steps), "
                            "no existing plan → running agent matching, showing draft, THINKING",
                            wf.id,
                            len(_plan_steps_current),
                        )
                        # Attach the validated plan to the workflow to mark draft phase complete
                        # This allows subsequent plan generations to be treated as final/revised
                        wf.plan = _draft_validation
                        _draft_payload, _draft_comment = (
                            await _run_agent_matching_and_embed(_plan_steps_current)
                        )
                        if _draft_payload:
                            try:
                                # Update the already-created journey with the draft payload.
                                # ``_journey_metadata`` is non-empty for ITSM
                                # PROJECT_CONTEXT (carries repo_url/branch/
                                # github_token); empty dict for all other
                                # journeys, in which case it is omitted.
                                _draft_matches = _draft_payload.get("matches", [])
                                if _draft_matches:
                                    await _planning_svc.update_journey(
                                        tenant_id=_planning_tenant_id,
                                        journey_id=wf.id,
                                        phases=_draft_matches,
                                        token=_planning_token,
                                        metadata=_journey_metadata or None,
                                    )
                                    logger.info(
                                        "[PLANNING] Workflow %s — draft payload updated via PATCH (metadata_keys=%s)",
                                        wf.id,
                                        list(_journey_metadata.keys()) if _journey_metadata else [],
                                    )
                            except Exception as _update_exc:
                                logger.warning(
                                    "[PLANNING] Failed to update journey %s with draft payload: %s",
                                    wf.id,
                                    _update_exc,
                                )
                        if _draft_comment:
                            yield _response_builder.format_sse_event(
                                {"type": "content", "content": _draft_comment}
                            )
                            logger.info(
                                "[PLANNING] Workflow %s — draft payload embedded, staying THINKING",
                                wf.id,
                            )
                        _eval_phase = EvaluationPhase.INDICATIVE
                        _eval_pending = True
                        _eval_with_context = _full_content
                        # ── Re-emit context form if LLM didn't ───────────────
                        # When modifying during context gathering, the LLM may
                        # only acknowledge + emit the updated plan without
                        # re-asking the context question.  Re-emit the last
                        # known context form so the frontend includes it in the
                        # next turn's messages (otherwise phase detection falls
                        # to INDICATIVE_JOURNEY and triggers a new plan).
                        if _context_gather_modify and not _has_context_form:
                            _last_form = self._extract_last_context_form(
                                request.messages
                            )
                            if _last_form:
                                yield _response_builder.format_sse_event(
                                    {
                                        "type": "content",
                                        "content": "\n\nNow, let's continue with context gathering:\n\n" + _last_form + "\n",
                                    }
                                )
                                logger.info(
                                    "[PLANNING] Workflow %s — re-emitted last context "
                                    "form after modify (LLM did not re-ask)",
                                    wf.id,
                                )
                        yield _emitter.thinking_in_progress()

                    elif _plan_steps_current:

                        # ── FINAL / REVISED PLAN ──────────────────────────────────
                        # Existing plan on workflow, plan steps in this
                        # response, no context form → this is the final (or revised)
                        # plan after context gathering or rejection.
                        # Run fresh agent matching and advance to PLAN_READY.
                        logger.info(
                            "[PLANNING] Workflow %s — FINAL/REVISED plan (%d steps), "
                            "existing plan present, no form → validating before agent matching",
                            wf.id,
                            len(_plan_steps_current),
                        )
                        _validated_plan = await self._plan_parser.build_validated_plan(
                            _plan_steps_current,
                            _full_content,
                        )
                        if _validated_plan.has_hard_errors:
                            logger.warning(
                                "[PLANNING] Workflow %s — validation blocked PLAN_READY: %s",
                                wf.id,
                                [
                                    result.message
                                    for result in _validated_plan.validation_results
                                    if result.severity.value == "ERROR"
                                ],
                            )
                            _validation_message = (
                                self._plan_parser.format_validation_errors(
                                    _validated_plan
                                )
                            )
                            if _validation_message:
                                yield _response_builder.format_sse_event(
                                    {
                                        "type": "content",
                                        "content": _validation_message,
                                    }
                                )
                            yield _emitter.thinking_in_progress()
                            yield _response_builder.build_stream_end_event()
                            yield "data: [DONE]\n\n"
                            return

                        _final_payload, _final_comment = (
                            await _run_agent_matching_and_embed(_plan_steps_current)
                        )
                        if _final_comment:
                            yield _response_builder.format_sse_event(
                                {"type": "content", "content": _final_comment}
                            )

                        # Detect review-gate response: the LLM confirmed approval
                        # but the backend's intent classifier missed it.  Emit
                        # plan_approved instead of re-emitting the full
                        # thinking → planning → awaiting_review cycle.
                        _is_review_gate = "Your plan has been approved" in _full_content

                        if _final_payload:
                            # Update the already-created journey with the final payload.
                            # Re-attach the same journey-level metadata so
                            # the final stored payload also carries the
                            # ITSM repo coordinates (without it, an
                            # earlier draft's metadata could be clobbered
                            # by this PATCH on the same journey).
                            try:
                                _final_matches = _final_payload.get("matches", [])
                                if _final_matches:
                                    await _planning_svc.update_journey(
                                        tenant_id=_planning_tenant_id,
                                        journey_id=wf.id,
                                        phases=_final_matches,
                                        token=_planning_token,
                                        metadata=_journey_metadata or None,
                                    )
                                    logger.info(
                                        "[PLANNING] Workflow %s — final payload updated via PATCH (metadata_keys=%s)",
                                        wf.id,
                                        list(_journey_metadata.keys()) if _journey_metadata else [],
                                    )
                            except Exception as _update_exc:
                                logger.warning(
                                    "[PLANNING] Failed to update journey %s with final payload: %s",
                                    wf.id,
                                    _update_exc,
                                )

                            _total_steps = len(_final_payload.get("matches", []))
                            # Embed journey-level metadata directly inside
                            # the execution_payload posted to attach_plan.
                            # The JourneyStoreWorkflow.attach_plan signal
                            # replaces ``self._payload`` with this dict,
                            # so any metadata we previously PATCHed via
                            # update_journey would otherwise be lost.
                            # (Belt-and-braces: the workflow signal also
                            # preserves prior metadata defensively, but we
                            # set it explicitly here so the value lands on
                            # the first store of the final payload.)
                            _final_payload_for_attach: dict[str, Any] = dict(_final_payload)
                            if _journey_metadata:
                                _existing_meta = _final_payload_for_attach.get("metadata") or {}
                                _final_payload_for_attach["metadata"] = {
                                    **_journey_metadata,
                                    **_existing_meta,
                                }
                            await _planning_svc.attach_plan(
                                tenant_id=_planning_tenant_id,
                                journey_id=wf.id,
                                plan_data={
                                    "plan": (
                                        _validated_plan.model_dump(mode="json")
                                        if hasattr(_validated_plan, "model_dump")
                                        else {}
                                    ),
                                    "execution_payload": _final_payload_for_attach,
                                },
                                token=_planning_token,
                            )

                            if _is_review_gate:
                                # Review gate — advance straight to APPROVED
                                _review_gate_approved = False
                                try:
                                    await _planning_svc.approve_plan(
                                        tenant_id=_planning_tenant_id,
                                        journey_id=wf.id,
                                        token=_planning_token,
                                    )
                                    _review_gate_approved = True
                                except Exception as _rg_err:
                                    _rg_is_http = False
                                    try:
                                        import httpx as _httpx

                                        _rg_is_http = isinstance(
                                            _rg_err, _httpx.HTTPStatusError
                                        )
                                    except Exception:
                                        pass
                                    if _rg_is_http:
                                        logger.error(
                                            "[PLANNING] Review gate approve failed for %s: %s",
                                            wf.id,
                                            _rg_err,
                                            exc_info=True,
                                        )
                                    else:
                                        logger.warning(
                                            "[PLANNING] Review gate approve skipped for %s: %s",
                                            wf.id,
                                            _rg_err,
                                        )
                                        _review_gate_approved = True  # non-HTTP error — proceed optimistically
                                if _review_gate_approved:
                                    yield _emitter.plan_approved()
                                logger.info(
                                    "[PLANNING] Workflow %s — review gate detected in LLM "
                                    "output, emitted plan_approved (skipped thinking/"
                                    "planning/awaiting_review cycle)",
                                    wf.id,
                                )
                            else:
                                yield _emitter.thinking_completed()
                                yield _emitter.planning_started()
                                yield _emitter.planning_completed(
                                    total_steps=_total_steps,
                                    execution_payload=_final_payload,
                                )
                                yield _emitter.awaiting_review_started()
                                _eval_phase = EvaluationPhase.REFINED
                                _eval_pending = True
                                _eval_with_context = _full_content
                        else:
                            logger.warning(
                                "[PLANNING] Workflow %s — agent matching failed on final plan, "
                                "staying THINKING",
                                wf.id,
                            )
                            yield _emitter.thinking_in_progress()

                    else:
                        # ── THINKING: context gathering, form present, or mid-convo ──
                        if _has_context_form:
                            logger.info(
                                "[PLANNING] Workflow %s — context form in response, staying THINKING",
                                wf.id,
                            )
                            yield _emitter.thinking_in_progress()
                        elif not _full_content.strip():
                            # Generated by GitHub Copilot
                            # LLM stream returned zero content — the upstream
                            # service is likely down (502/504). Surface a clear
                            # error so the UI does not hang silently.
                            logger.error(
                                "[PLANNING] Workflow %s — LLM returned empty content "
                                "(upstream service unavailable), sending error to client",
                                wf.id,
                            )
                            _err_payload = {
                                "type": "error",
                                "error": (
                                    "The AI service is temporarily unavailable. "
                                    "Please try again in a few moments."
                                ),
                            }
                            yield _response_builder.format_sse_event(_err_payload)
                        else:
                            logger.info(
                                "[PLANNING] Workflow %s — no plan steps / no form, staying THINKING",
                                wf.id,
                            )
                            yield _emitter.thinking_in_progress()

                # Optional LLM-as-judge scoring (config-driven)
                _eval_enabled = os.getenv("EVAL_MODE", "false").lower() == "true"
                if (
                    _eval_enabled
                    and _eval_pending
                    and request.chat_id
                    and _eval_phase
                    and _eval_with_context
                ):
                    asyncio.create_task(
                        get_evaluation_service().run_evaluation(
                            chat_id=request.chat_id,
                            phase=_eval_phase,
                            raw_user_messages=_raw_eval_messages,
                            with_context_output=_eval_with_context,
                            model=_eval_model,
                            tenant_config=tenant_config,
                        )
                    )
                    yield _response_builder.format_sse_event(
                        {
                            "type": "evaluation_triggered",
                            "evaluation_pending": True,
                            "evaluation_phase": _eval_phase.value,
                            "chat_id": request.chat_id,
                        }
                    )
                    logger.info(
                        "[EVAL] Background evaluation task started — phase=%s chat_id=%s",
                        _eval_phase.value,
                        request.chat_id,
                    )

                yield _response_builder.build_stream_end_event()
                yield "data: [DONE]\n\n"
                return
            # ── End planning branch ───────────────────────────────────────────────

            # Use client-supplied model if provided; fall back to env var.
            # Apply same tenant allowlist check as the planning branch above.
            model_from_env = os.getenv("CHAT_MODEL", "bedrock-claude-3-5-sonnet")
            chosen_model = request.model or model_from_env
            if (
                tenant_config.allowed_models
                and chosen_model not in tenant_config.allowed_models
            ):
                raise HTTPException(
                    status_code=400,
                    detail=(
                        f"Model '{chosen_model}' is not in the allowed model list for this tenant. "
                        f"Available: {tenant_config.allowed_models}"
                    ),
                )
            request.model = chosen_model

            # Detect skill via LLM and inject system prompt
            await self._detect_and_inject_prompt(request, tenant_config)

            logger.info(
                f"Streaming chat for tenant: {tenant_id}, model: {request.model}, "
                f"agentic_mode: {request.agentic_mode}, txn: {transaction_id}, product: {product_caller}, "
                f"documents: {len(request.documents) if request.documents else 0}"
            )

            # Check if agentic mode is enabled (RIAI-937)
            if request.agentic_mode and tenant_config.agentic_mode_enabled:
                # Use AgenticOrchestrator for decision loop (non-streaming)
                # Then convert the final response to SSE stream
                logger.info(f"Using AgenticOrchestrator for tenant: {tenant_id}")

                import time as _time
                import uuid as _uuid

                _agentic_session_id = str(_uuid.uuid4())
                _agentic_start_time = _time.time()

                orchestrator = AgenticOrchestrator(
                    tenant_config=tenant_config,
                    transaction_id=transaction_id,
                    product_caller=product_caller,
                )

                # ✅ Emit event: Workflow step generation started (only for Journey Approach selections)
                if await self._is_journey_approach_selection(request, tenant_config):
                    generation_start_event = {
                        "type": "workflow_step_generation_started",
                        "timestamp": datetime.utcnow().isoformat(),
                        "message": "Starting workflow step generation based on your selection...",
                        "metadata": MetadataBuilder(
                            tenant_id=tenant_id,
                            transaction_id=transaction_id,
                            session_id=_agentic_session_id,
                        )
                        .for_streaming(
                            elapsed_ms=int((_time.time() - _agentic_start_time) * 1000)
                        )
                        .build(),
                    }
                    yield f"data: {json.dumps(generation_start_event)}\n\n"
                    logger.info(
                        f"[GENERATION] workflow_step_generation_started for tenant: {tenant_id}"
                    )

                # Retry constants for transient orchestrator failures
                _ORCH_MAX_RETRIES = 3
                _ORCH_RETRY_DELAY = 2  # seconds; doubles each attempt (2s, 4s)
                _TRANSIENT_KEYWORDS = ("timeout", "connection", "503", "connect")
                response = None
                _orch_last_exc: Exception | None = None

                for _orch_attempt in range(1, _ORCH_MAX_RETRIES + 1):
                    try:
                        response = await orchestrator.run(request)

                        # If the orchestrator returned an error response, check if transient
                        if (
                            response.agentic_metadata
                            and response.agentic_metadata.state == AgenticState.ERROR
                            and _orch_attempt < _ORCH_MAX_RETRIES
                        ):
                            _err_content = (
                                (response.choices[0].message.content or "")
                                if response.choices
                                else ""
                            )
                            if any(
                                kw in _err_content.lower() for kw in _TRANSIENT_KEYWORDS
                            ):
                                _wait = _ORCH_RETRY_DELAY * (2 ** (_orch_attempt - 1))
                                logger.warning(
                                    f"[RETRY][journey_builder_service] Orchestrator returned "
                                    f"transient error response "
                                    f"(attempt {_orch_attempt}/{_ORCH_MAX_RETRIES}), "
                                    f"retrying in {_wait}s: {_err_content[:200]}"
                                )
                                await asyncio.sleep(_wait)
                                continue

                        break  # Success or non-transient error — stop retrying

                    except Exception as e:
                        _orch_last_exc = e
                        _err_str = str(e).lower()
                        _is_transient = any(
                            kw in _err_str for kw in _TRANSIENT_KEYWORDS
                        )
                        if _is_transient and _orch_attempt < _ORCH_MAX_RETRIES:
                            _wait = _ORCH_RETRY_DELAY * (2 ** (_orch_attempt - 1))
                            logger.warning(
                                f"[RETRY][journey_builder_service] Orchestrator transient "
                                f"failure (attempt {_orch_attempt}/{_ORCH_MAX_RETRIES}), "
                                f"retrying in {_wait}s: {e!s}"
                            )
                            await asyncio.sleep(_wait)
                        else:
                            logger.error(
                                f"AgenticOrchestrator failed for tenant {tenant_id}: {e}",
                                exc_info=True,
                            )
                            error_event = {
                                "type": "orchestrator_error",
                                "timestamp": datetime.utcnow().isoformat(),
                                "message": f"Agentic orchestrator failed: {e!s}",
                                "metadata": MetadataBuilder(
                                    tenant_id=tenant_id,
                                    transaction_id=transaction_id,
                                    session_id=_agentic_session_id,
                                )
                                .for_streaming(
                                    elapsed_ms=int(
                                        (_time.time() - _agentic_start_time) * 1000
                                    )
                                )
                                .build(),
                            }
                            yield f"data: {json.dumps(error_event)}\n\n"
                            yield "data: [DONE]\n\n"
                            return

                if response is None:
                    # Safety fallback: all retries exhausted via exception path
                    logger.error(
                        f"AgenticOrchestrator failed for tenant {tenant_id} after "
                        f"{_ORCH_MAX_RETRIES} attempts: {_orch_last_exc}",
                        exc_info=True,
                    )
                    error_event = {
                        "type": "orchestrator_error",
                        "timestamp": datetime.utcnow().isoformat(),
                        "message": (
                            f"Agentic orchestrator failed after {_ORCH_MAX_RETRIES} retries: "
                            f"{_orch_last_exc!s}"
                        ),
                        "metadata": MetadataBuilder(
                            tenant_id=tenant_id,
                            transaction_id=transaction_id,
                            session_id=_agentic_session_id,
                        )
                        .for_streaming(
                            elapsed_ms=int((_time.time() - _agentic_start_time) * 1000)
                        )
                        .build(),
                    }
                    yield f"data: {json.dumps(error_event)}\n\n"
                    yield "data: [DONE]\n\n"
                    return

                # ✅ Check for empty response from orchestrator
                if not (
                    response.choices
                    and response.choices[0].message
                    and response.choices[0].message.content
                ):
                    logger.warning(
                        f"Orchestrator returned empty response for tenant: {tenant_id}"
                    )
                    warning_event = {
                        "type": "orchestrator_warning",
                        "timestamp": datetime.utcnow().isoformat(),
                        "message": "Orchestrator returned an empty response",
                        "metadata": MetadataBuilder(
                            tenant_id=tenant_id,
                            transaction_id=transaction_id,
                            session_id=_agentic_session_id,
                        )
                        .for_streaming(
                            elapsed_ms=int((_time.time() - _agentic_start_time) * 1000)
                        )
                        .build(),
                    }
                    yield f"data: {json.dumps(warning_event)}\n\n"

                # ✅ **BRIDGE**: Extract workflow plan from LLM content and build execution payload
                # The LLM returns the workflow plan as text/JSON in the message content
                # (finish_reason=stop, NOT tool_calls), so we parse the content directly.
                logger.info(f"Starting workflow plan parsing for tenant: {tenant_id}")
                execution_payload = None

                if response.choices and response.choices[0].message:
                    content = response.choices[0].message.content or ""

                    # ✅ Use queue-based pattern (like executor) for real-time event streaming
                    # Create async queue for parsing events
                    parsing_event_queue: asyncio.Queue = asyncio.Queue()

                    # Callback that puts events in queue (non-blocking)
                    async def on_parsing_event(event_type: str, data: dict):
                        """Put parsing events into queue as they occur"""
                        event = {
                            "type": event_type,
                            "timestamp": datetime.utcnow().isoformat(),
                            "message": (
                                f"Workflow plan parsed ({data.get('total_steps', 0)} steps via {data.get('extraction_strategy', 'unknown')})"
                                if event_type == "workflow_parsed"
                                else f"Agents matched for {data.get('total_matched', 0)} steps (strategy: {data.get('matching_strategy', 'unknown')})"
                            ),
                            "metadata": MetadataBuilder(
                                tenant_id=tenant_id,
                                transaction_id=transaction_id,
                                session_id=_agentic_session_id,
                            )
                            .for_streaming(
                                elapsed_ms=int(
                                    (_time.time() - _agentic_start_time) * 1000
                                )
                            )
                            .for_agentic(
                                agentic_mode=True,
                                agentic_state=(
                                    response.agentic_metadata.state
                                    if response.agentic_metadata
                                    else None
                                ),
                            )
                            .build(),
                            **data,  # Include event-specific data (total_steps, extraction_strategy, etc.)
                        }
                        await parsing_event_queue.put(event)

                    # Run parsing in BACKGROUND TASK (key difference from previous callback-based approach)
                    async def run_parsing():
                        try:
                            result = await self._parse_workflow_plan_from_content(
                                content,
                                tenant_id,
                                on_parsing_event=on_parsing_event,
                                active_skill=getattr(request, "active_skill", None),
                            )
                            await parsing_event_queue.put({"_DONE_": True})  # Sentinel
                            return result
                        except Exception as e:
                            logger.error(f"Parsing failed: {e}", exc_info=True)
                            await parsing_event_queue.put(e)  # Put error
                            await parsing_event_queue.put({"_DONE_": True})  # Sentinel
                            raise

                    # KEY: Create background task (doesn't block main generator)
                    parsing_task = asyncio.create_task(run_parsing())

                    # ✅ MAIN LOOP: Stream parsing events as they arrive (like executor)
                    while True:
                        parsing_event = await parsing_event_queue.get()

                        # Check for completion sentinel
                        if isinstance(parsing_event, dict) and parsing_event.get(
                            "_DONE_"
                        ):
                            # Wait for task to complete and get result
                            try:
                                execution_payload = await parsing_task
                            except Exception as e:
                                logger.error(f"Parsing task failed: {e}")
                                execution_payload = None
                            break

                        # Check for exception
                        if isinstance(parsing_event, Exception):
                            error_event = {
                                "type": "parsing_error",
                                "timestamp": datetime.utcnow().isoformat(),
                                "message": f"Parsing failed: {parsing_event!s}",
                                "error": str(parsing_event),
                            }
                            yield f"data: {json.dumps(error_event)}\n\n"
                            logger.error(
                                f"Parsing error event emitted: {parsing_event}"
                            )
                            break

                        # Yield event immediately as it arrives (real-time streaming)
                        yield f"data: {json.dumps(parsing_event)}\n\n"
                        logger.info(
                            f"Yielded parsing event: {parsing_event.get('type')}"
                        )

                if execution_payload:
                    matches = execution_payload.get("matches", [])
                    total_matched = len(matches)

                    logger.info(
                        f"Parsed workflow plan from LLM content: "
                        f"{total_matched} steps. "
                        f"Embedding payload for user confirmation."
                    )

                    # ========== CONSTRUCT NARRATIVE WITH REAL AGENTS ==========
                    # Replace LLM's step-only content with complete narrative including real agents
                    original_content = response.choices[0].message.content
                    constructed_narrative = self._construct_narrative_with_real_agents(
                        llm_content=original_content,
                        execution_payload=execution_payload,
                    )
                    response.choices[0].message.content = constructed_narrative
                    logger.info(
                        f"Replaced LLM content with constructed narrative including {total_matched} real agents"
                    )

                    # Attach to agentic_metadata for downstream embedding
                    if response.agentic_metadata:
                        response.agentic_metadata.execution_payload = execution_payload
                    # Store payload on the workflow for retrieval by the execute endpoint
                    _skey_ns = self._session_key(tenant_id, request.conversation_id)
                    _agentic_store_wf_id = self._extract_workflow_id_from_context(
                        request, tenant_id, request.conversation_id
                    )
                    if _agentic_store_wf_id:
                        try:
                            await _planning_svc.store_execution_payload(
                                _agentic_store_wf_id, execution_payload
                            )
                        except Exception as _store_err:
                            logger.warning(
                                "[PLANNING] Could not store execution_payload for workflow %s: %s",
                                _agentic_store_wf_id,
                                _store_err,
                            )
                else:
                    logger.info(
                        "No workflow plan detected in LLM content (discovery phase)"
                    )

                # Convert response to SSE stream
                logger.info(
                    f"Converting agentic response to SSE stream, state: {response.agentic_metadata.state if response.agentic_metadata else 'none'}"
                )
                async for chunk in self._convert_response_to_stream(
                    response,
                    tenant_id,
                    transaction_id,
                    product_caller,
                    request.model,
                    chat_id=request.chat_id,
                    conversation_messages=request.messages,  # ✅ Pass conversation for stateless step tracking
                    active_skill=getattr(request, "active_skill", None),
                ):
                    yield chunk

                # ✅ PROACTIVE PREVIEW (agentic path): If the LLM just emitted Stage 3 CTA
                # (JourneyApproach BUTTON_GROUP), immediately call generate_new_workflow MCP
                # with basic context so Canvas left panel shows proven steps BEFORE user picks.
                agentic_content = (
                    response.choices[0].message.content
                    if response.choices and response.choices[0].message
                    else ""
                ) or ""
                if (
                    "JourneyApproach" in agentic_content
                    and "BUTTON_GROUP" in agentic_content
                ):
                    logger.info(
                        f"[PREVIEW] Stage 3 CTA detected in agentic response for tenant: {tenant_id} "
                        f"— triggering proven_journey_preview MCP call"
                    )
                    async for preview_chunk in self._emit_proven_journey_preview(
                        request, tenant_config, tenant_id, transaction_id
                    ):
                        yield preview_chunk
            else:
                # Fallback to simple single-call streaming mode (non-agentic)
                connector = MCPConnector(
                    tenant_config=tenant_config,
                    transaction_id=transaction_id,
                    product_caller=product_caller,
                )

                # ✅ Create StreamResponseBuilder to handle metadata injection
                response_builder = StreamResponseBuilder(
                    tenant_id=tenant_id,
                    transaction_id=transaction_id,
                    product_caller=product_caller,
                    model=request.model,
                    chat_id=request.chat_id,
                    custom_metadata=custom_metadata,
                    enable_journey_context_tracking=True,  # ✅ Enable journey building context events
                    conversation_messages=request.messages,  # ✅ Pass conversation for stateless step tracking
                )

                # Get raw stream from MCP connector
                raw_stream = connector.chat_completion_stream(request)

                # ✅ Use response builder to wrap stream with metadata AND journey context tracking
                async for chunk in response_builder.wrap_stream_with_context_tracking(
                    raw_stream,
                    litellm_base_url=tenant_config.litellm_proxy_url,
                    litellm_api_key=tenant_config.litellm_api_key or "",
                ):
                    yield chunk

                # ✅ PROACTIVE PREVIEW: If Stage 3 CTA (MethodOne/Custom buttons) detected,
                # immediately call generate_new_workflow MCP with basic context and emit
                # proven_journey_preview so Canvas left panel shows steps before user selects.
                if response_builder.has_journey_approach_cta():
                    logger.info(
                        f"[PREVIEW] Stage 3 CTA detected for tenant: {tenant_id} — "
                        f"triggering proven_journey_preview MCP call"
                    )
                    async for preview_chunk in self._emit_proven_journey_preview(
                        request, tenant_config, tenant_id, transaction_id
                    ):
                        yield preview_chunk

                # Log completion stats
                stats = response_builder.get_stats()
                logger.info(
                    f"Streaming completed for tenant: {tenant_id}, "
                    f"session: {stats['session_id']}, "
                    f"chunks: {stats['chunk_count']}, "
                    f"time: {stats['elapsed_ms']}ms"
                )

        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Error in streaming: {e!s}", exc_info=True)
            raise HTTPException(
                status_code=500, detail=f"Error processing stream: {e!s}"
            )

    async def execute_workflow_stream(
        self,
        workflow_id: str,
        step_selection: dict | None,
        tenant_id: str,
        transaction_id: str | None = None,
        product_caller: str | None = None,
        subject_token: str | None = None,
        presigned_urls: list[str] | None = None,
    ):
        """
        Stream execution of an already-approved workflow via the Temporal executor.

        This mirrors the execution block inside chat_completion_stream exactly:
        same helper, same event interception, same HITL registration, same
        stream_lifecycle / PPT offer logic — minus the pre-execution LLM reasoning.

        The caller (execute router) passes execution_payload_ready workflow_id
        and optionally a step_selection to run a phase or individual step.
        """
        import time as _exec_time

        try:
            tenant_config = self.tenant_repo.get_tenant_config(tenant_id)
            if not tenant_config:
                raise HTTPException(
                    status_code=404, detail=f"Tenant not found: {tenant_id}"
                )

            _planning_svc = get_execution_service_client()
            _planning_tenant_id = tenant_id
            _planning_token: str | None = subject_token

            try:
                _state_dict = await _planning_svc.get_journey_state(
                    tenant_id=_planning_tenant_id,
                    journey_id=workflow_id,
                    token=_planning_token,
                )
                wf = _state_dict_to_workflow(_state_dict, journey_id=workflow_id)
            except Exception:
                raise HTTPException(
                    status_code=404, detail=f"Workflow {workflow_id} not found."
                )

            if wf.state != WorkflowState.APPROVED:
                raise HTTPException(
                    status_code=409,
                    detail=(
                        f"Workflow {workflow_id} is in state {wf.state.value}; "
                        "must be APPROVED to execute."
                    ),
                )

            matching_payload = wf.execution_payload
            if not matching_payload:
                raise HTTPException(
                    status_code=409,
                    detail=f"Workflow {workflow_id} has no stored execution payload.",
                )

            # All execution goes through the Execution Service via HTTP.
            # The journey already exists from the planning phase (workflow_id).
            _exec_client = get_execution_service_client()

            _payload_step_count = len(matching_payload.get("matches", []))

            execution_failed = False
            execution_counts = {
                "steps_completed": 0,
                "steps_failed": 0,
                "steps_skipped": 0,
                "total_steps": 0,
            }
            _exec_emitter = AgentActivityEmitter(workflow_id=workflow_id)
            yield _exec_emitter.executing_started(total_steps=_payload_step_count)

            _exec_start = _exec_time.time()

            try:
                _exec_conversation_summary = await _build_execution_conversation_summary(
                    request, tenant_config, transaction_id
                )
                async for event_str in _exec_client.execute_journey_stream(
                    tenant_id=tenant_id,
                    journey_id=workflow_id,
                    phase_ids=(
                        step_selection.get("phases") if step_selection else None
                    ),
                    step_ids=(
                        step_selection.get("step_ids") if step_selection else None
                    ),
                    presigned_urls=presigned_urls,
                    conversation_summary=_exec_conversation_summary,
                    token=_planning_token,
                ):
                    yield event_str
                    # Parse journey_run_completed for PPT detection
                    try:
                        if event_str.startswith("data: "):
                            event_json = json.loads(event_str[6:].strip())
                            is_journey_run_completed = (
                                event_json.get("type") == "event"
                                and event_json.get("eventName") == "journey_lifecycle"
                                and event_json.get("eventStatus")
                                == "journey_run_completed"
                            )
                            if is_journey_run_completed:
                                ev_data = event_json.get("data", {})
                                execution_failed = ev_data.get("status") == "failed"
                                execution_counts["steps_completed"] = ev_data.get(
                                    "steps_completed", 0
                                )
                                execution_counts["steps_failed"] = ev_data.get(
                                    "steps_failed", 0
                                )
                                execution_counts["steps_skipped"] = ev_data.get(
                                    "steps_skipped", 0
                                )
                                execution_counts["total_steps"] = ev_data.get(
                                    "total_steps", 0
                                )
                    except Exception:
                        pass
            except Exception as _exec_err:
                logger.error("Execution stream failed: %s", _exec_err, exc_info=True)
                execution_failed = True

            _stream_end_event = {
                'type': 'event',
                'eventName': 'stream_lifecycle',
                'eventStatus': 'completed',
                'eventMessage': 'Execution stream ended',
                'task_name': 'execution',
                'task_response': 'EXECUTOR',
                'is_task_complete': not execution_failed,
                'journey_status': 'failed' if execution_failed else 'success',
                'steps_completed': execution_counts['steps_completed'],
                'steps_failed': execution_counts['steps_failed'],
                'steps_skipped': execution_counts['steps_skipped'],
                'total_steps': execution_counts['total_steps'],
                'total_time_ms': int((_exec_time.time() - _exec_start) * 1000),
                'total_chunks': 0,
                'total_characters': 0,
                'timestamp': datetime.utcnow().isoformat(),
            }
            emit_control_team_event(_stream_end_event)
            yield f"data: {json.dumps(_stream_end_event)}\n\n"

            if execution_failed:
                yield _exec_emitter.executing_completed(
                    total_steps=execution_counts.get("total_steps", 0),
                )
                logger.warning(
                    "Execution stream ended with failure for tenant: %s, "
                    "failed: %d, skipped: %d",
                    tenant_id,
                    execution_counts["steps_failed"],
                    execution_counts["steps_skipped"],
                )
                try:
                    await asyncio.sleep(0.5)
                    failure_content = (
                        "\n\nExecution encountered a failure and was stopped. "
                        "Please review the error details above before retrying."
                    )
                    yield f"data: {json.dumps({'type': 'content', 'content': failure_content})}\n\n"
                except Exception:
                    pass
                yield "data: [DONE]\n\n"
                return

            # ── POST-EXECUTION (success): auto-emit ppt_generated ────────
            yield _exec_emitter.executing_completed(
                total_steps=execution_counts.get("total_steps", 0),
            )
            yield _exec_emitter.journey_complete()

            logger.info(
                "Execution stream complete for tenant: %s, auto-emitting ppt_generated event",
                tenant_id,
            )
            yield f"data: {json.dumps({'type': 'ppt_generated', 'workflow_id': journey_id, 'timestamp': datetime.utcnow().isoformat()})}\n\n"
            logger.info("ppt_generated event emitted for workflow: %s", journey_id)

            try:
                await asyncio.sleep(1.0)
                ppt_offer_content = (
                    "\n\nAll journey steps have been executed successfully! 🎉\n\n"
                    "```json\n"
                    "{\n"
                    '  "question": "Would you like me to generate a comprehensive presentation deck summarizing this entire transformation journey?",\n'
                    '  "options": [\n'
                    '    {"value": "0", "label": "Yes, Generate PPT"},\n'
                    '    {"value": "1", "label": "No, Thank You"}\n'
                    "  ]\n"
                    "}\n"
                    "```"
                )
                yield f"data: {json.dumps({'type': 'content', 'content': ppt_offer_content})}\n\n"
            except Exception as _ppt_offer_err:
                logger.error(
                    "Post-execution PPT offer failed: %s", _ppt_offer_err, exc_info=True
                )

            yield "data: [DONE]\n\n"

        except HTTPException:
            raise
        except Exception as e:
            logger.error("Error in execute_workflow_stream: %s", e, exc_info=True)
            raise HTTPException(
                status_code=500, detail=f"Error processing execute stream: {e!s}"
            )

    async def reconnect_workflow_stream(
        self,
        workflow_id: str,
        tenant_id: str,
        transaction_id: str | None = None,
        product_caller: str | None = None,
        subject_token: str | None = None,
    ):
        """
        Reconnect to a journey that is currently executing or already complete.

        Replays all execution events via the Execution Service GET /stream
        endpoint, then emits the same post-execution flow (stream_lifecycle,
        executing_completed, journey_complete, ppt_generated, PPT offer, [DONE])
        so the UI gets the full experience on reconnection after timeout.
        """
        import time as _exec_time

        try:
            tenant_config = self.tenant_repo.get_tenant_config(tenant_id)
            if not tenant_config:
                raise HTTPException(
                    status_code=404, detail=f"Tenant not found: {tenant_id}"
                )

            _exec_client = get_execution_service_client()
            _planning_token: str | None = subject_token

            try:
                _state_dict = await _exec_client.get_journey_state(
                    tenant_id=tenant_id,
                    journey_id=workflow_id,
                    token=_planning_token,
                )
                wf = _state_dict_to_workflow(_state_dict, journey_id=workflow_id)
            except Exception:
                raise HTTPException(
                    status_code=404, detail=f"Workflow {workflow_id} not found."
                )

            raw_status = _state_dict.get("status", "")
            # Allow reconnection only when the journey is running or finished
            allowed_statuses = {"EXECUTING", "running", "success", "failed", "COMPLETE"}
            if wf.state not in (WorkflowState.APPROVED,) and raw_status not in allowed_statuses:
                raise HTTPException(
                    status_code=409,
                    detail=(
                        f"Workflow {workflow_id} is in state {raw_status}; "
                        "reconnect is only supported for executing or completed journeys."
                    ),
                )

            execution_failed = False
            execution_counts = {
                "steps_completed": 0,
                "steps_failed": 0,
                "steps_skipped": 0,
                "total_steps": 0,
            }
            _exec_emitter = AgentActivityEmitter(workflow_id=workflow_id)
            _exec_start = _exec_time.time()

            try:
                async for event_str in _exec_client.stream_journey_events(
                    tenant_id=tenant_id,
                    journey_id=workflow_id,
                    token=_planning_token,
                ):
                    # Skip [DONE] from the inner stream — we emit our own at the end
                    if event_str.strip() == "data: [DONE]":
                        continue
                    yield event_str
                    # Parse journey_run_completed for PPT detection
                    try:
                        if event_str.startswith("data: "):
                            event_json = json.loads(event_str[6:].strip())
                            is_journey_run_completed = (
                                event_json.get("type") == "event"
                                and event_json.get("eventName") == "journey_lifecycle"
                                and event_json.get("eventStatus")
                                == "journey_run_completed"
                            )
                            if is_journey_run_completed:
                                ev_data = event_json.get("data", {})
                                execution_failed = ev_data.get("status") == "failed"
                                execution_counts["steps_completed"] = ev_data.get(
                                    "steps_completed", 0
                                )
                                execution_counts["steps_failed"] = ev_data.get(
                                    "steps_failed", 0
                                )
                                execution_counts["steps_skipped"] = ev_data.get(
                                    "steps_skipped", 0
                                )
                                execution_counts["total_steps"] = ev_data.get(
                                    "total_steps", 0
                                )
                    except Exception:
                        pass
            except Exception as _exec_err:
                logger.error("Reconnect stream failed: %s", _exec_err, exc_info=True)
                execution_failed = True

            _stream_end_event = {
                'type': 'event',
                'eventName': 'stream_lifecycle',
                'eventStatus': 'completed',
                'eventMessage': 'Execution stream ended (reconnect)',
                'task_name': 'execution',
                'task_response': 'EXECUTOR',
                'is_task_complete': not execution_failed,
                'journey_status': 'failed' if execution_failed else 'success',
                'steps_completed': execution_counts['steps_completed'],
                'steps_failed': execution_counts['steps_failed'],
                'steps_skipped': execution_counts['steps_skipped'],
                'total_steps': execution_counts['total_steps'],
                'total_time_ms': int((_exec_time.time() - _exec_start) * 1000),
                'total_chunks': 0,
                'total_characters': 0,
                'timestamp': datetime.utcnow().isoformat(),
            }
            emit_control_team_event(_stream_end_event)
            yield f"data: {json.dumps(_stream_end_event)}\n\n"

            if execution_failed:
                yield _exec_emitter.executing_completed(
                    total_steps=execution_counts.get("total_steps", 0),
                )
                logger.warning(
                    "Reconnect stream ended with failure for tenant: %s, "
                    "failed: %d, skipped: %d",
                    tenant_id,
                    execution_counts["steps_failed"],
                    execution_counts["steps_skipped"],
                )
                try:
                    await asyncio.sleep(0.5)
                    failure_content = (
                        "\n\nExecution encountered a failure and was stopped. "
                        "Please review the error details above before retrying."
                    )
                    yield f"data: {json.dumps({'type': 'content', 'content': failure_content})}\n\n"
                except Exception:
                    pass
                yield "data: [DONE]\n\n"
                return

            # ── POST-EXECUTION (success): auto-emit ppt_generated ────────
            yield _exec_emitter.executing_completed(
                total_steps=execution_counts.get("total_steps", 0),
            )
            yield _exec_emitter.journey_complete()

            logger.info(
                "Reconnect stream complete for tenant: %s, auto-emitting ppt_generated event",
                tenant_id,
            )
            yield f"data: {json.dumps({'type': 'ppt_generated', 'workflow_id': workflow_id, 'timestamp': datetime.utcnow().isoformat()})}\n\n"
            logger.info("ppt_generated event emitted for workflow (reconnect): %s", workflow_id)

            try:
                await asyncio.sleep(1.0)
                ppt_offer_content = (
                    "\n\nAll journey steps have been executed successfully! 🎉\n\n"
                    "```json\n"
                    "{\n"
                    '  "question": "Would you like me to generate a comprehensive presentation deck summarizing this entire transformation journey?",\n'
                    '  "options": [\n'
                    '    {"value": "0", "label": "Yes, Generate PPT"},\n'
                    '    {"value": "1", "label": "No, Thank You"}\n'
                    "  ]\n"
                    "}\n"
                    "```"
                )
                yield f"data: {json.dumps({'type': 'content', 'content': ppt_offer_content})}\n\n"
            except Exception as _ppt_offer_err:
                logger.error(
                    "Reconnect PPT offer failed: %s", _ppt_offer_err, exc_info=True
                )

            yield "data: [DONE]\n\n"

        except HTTPException:
            raise
        except Exception as e:
            logger.error("Error in reconnect_workflow_stream: %s", e, exc_info=True)
            raise HTTPException(
                status_code=500, detail=f"Error processing reconnect stream: {e!s}"
            )

    # ── Cluster 4 Stage A/B helpers ──────────────────────────────────────────

    def _render_plan_markdown(self, wf) -> str:
        """Render a Workflow's plan as grouped-by-phase markdown. Shared by both plan paths."""
        return self._plan_parser.render_plan_markdown(wf)

    async def _run_agent_matching_for_workflow(
        self, wf, tenant_id: str
    ) -> tuple[dict | None, int, int]:
        """Build step payload from workflow plan and run hybrid agent matching."""
        return await self._plan_parser.run_agent_matching_for_workflow(wf, tenant_id)

    def _build_workflow_state_transition_event(
        self,
        workflow_id: str,
        from_state: str | None,
        state: str,
        trigger: str,
    ) -> dict:
        event = {
            "type": "workflow_state_transition",
            "workflow_id": workflow_id,
            "state": state,
            "trigger": trigger,
            "timestamp": datetime.utcnow().isoformat(),
        }
        if from_state:
            event["from_state"] = from_state
        return event

    async def _generate_llm_ppt_confirmation_message(
        self,
        request: ChatCompletionRequest,
        tenant_config,
        transaction_id: str,
        product_caller: str | None,
        workflow_stage: str,
        pending_reason: str,
    ) -> str:
        """Generate a natural confirmation prompt for PPT when context is incomplete."""
        # Generated by GitHub Copilot
        # Keep this deterministic and local to avoid extra LiteLLM round-trips
        # during in-flight execution utility requests.
        return (
            f"{pending_reason} "
            "Would you like to proceed with PPT generation using the available information?"
        )

    async def _detect_ppt_response(
        self, request: ChatCompletionRequest, tenant_config=None
    ) -> str | None:
        """Detect a GeneratePPT response. Returns 'yes', 'no', or None."""
        return await self._intent_detector.detect_ppt_response(request, tenant_config)

    async def _detect_ppt_word_response(
        self, request: ChatCompletionRequest, tenant_config=None
    ) -> str | None:
        """Detect a GeneratePPT/Word response. Returns 'ppt', 'word', 'no', or None."""
        return await self._intent_detector.detect_ppt_word_response(
            request, tenant_config
        )

    async def _detect_explore_journey_response(
        self, request: ChatCompletionRequest, tenant_config=None
    ) -> str | None:
        """Detect an ExploreJourney response. Returns 'yes', 'no', or None."""
        return await self._intent_detector.detect_explore_journey_response(
            request, tenant_config
        )

    async def _detect_mid_journey_intent(
        self,
        request: ChatCompletionRequest,
        tenant_config: "TenantConfig",
        has_workflow: bool = False,
        has_active_form: bool = False,
    ) -> str:
        """Classify whether a message is journey-building or a general knowledge question.

        When ``has_workflow`` is True (active workflow exists), the classifier
        is biased toward ``"journey"`` — short/ambiguous messages default to
        journey so the workflow is not disrupted.

        When ``has_workflow`` is False (no active workflow), the classifier
        determines whether the user wants to **build a new journey** or is
        asking a **general/enterprise knowledge question** that should go
        to ask_mode instead.

        Returns:
            ``"journey"`` — the message is about building or managing a journey.
            ``"general"`` — general/enterprise knowledge question → ask_mode.
        """
        last_user_text = ""
        for msg in reversed(request.messages):
            if msg.role == "user" and msg.content:
                last_user_text = (
                    msg.content if isinstance(msg.content, str) else str(msg.content)
                ).strip()
                break

        if not last_user_text:
            return "journey"

        if has_workflow:
            system_prompt = (
                "You are a context-switch detector for the Reinvention Console. "
                "The user is currently in JOURNEY-BUILDING mode (active workflow). "
                "Your job is to detect if the user is SWITCHING CONTEXT to ask a "
                "completely unrelated general question, or if they are continuing "
                "in the current journey mode.\n\n"
                'DEFAULT BEHAVIOUR: Stay in journey mode (return "journey"). '
                'Only return "general" when the user is CLEARLY switching context '
                "to an unrelated topic.\n\n"
                "You will also see the assistant's last message for context. "
                "If the assistant asked a question or presented a form, the user's "
                "reply is almost always a continuation of the journey — even if "
                "it sounds like a general statement.\n\n"
                'STAY IN JOURNEY (return "journey") — no context switch:\n'
                "- ANY response that relates to the assistant's last question or form\n"
                "- User providing answers, context, requirements, preferences, or details\n"
                "- Statements describing needs, scope, or expectations for the project\n"
                "- Questions about journey steps, phases, execution status or output\n"
                "- Requests to generate PPT, Word documents, presentations\n"
                "- Plan modifications, approvals, rejections, re-planning\n"
                '- Short confirmations like "yes", "no", "approve", "looks good"\n'
                "- Requests to BUILD, CREATE, MIGRATE, PLAN, or START something\n"
                "- Incident resolution requests\n\n"
                'CONTEXT SWITCH (return "general") — user is breaking away:\n'
                "- A question completely unrelated to the assistant's last message "
                'AND unrelated to the journey (e.g. "what is Kubernetes?", '
                '"show me React training videos")\n'
                "- Enterprise knowledge queries with NO connection to the current workflow\n"
                "- The user is explicitly asking for information on a different topic\n\n"
                "RULES:\n"
                "- Return ONLY valid JSON, no markdown fences, no extra text.\n"
                '- Default is "journey" — only switch when you are CONFIDENT '
                "the user is changing topics entirely.\n"
                '- If uncertain, ALWAYS return "journey".\n'
                '- Short/ambiguous messages are "journey".\n'
                "- Statements about requirements (support, maintenance, timelines, "
                'scope, etc.) are "journey" — the user is providing input.\n\n'
                "OUTPUT FORMAT (exactly one of):\n"
                '{"intent": "journey"}\n'
                '{"intent": "general"}'
            )

            # When a form is active, append extra instructions making the
            # classifier even more conservative. Form answers can look like
            # anything (single words, key:value, free text, "skip", etc.)
            # so only truly standalone questions should return "general".
            if has_active_form:
                system_prompt += (
                    "\n\nCRITICAL CONTEXT: There is an ACTIVE context-gathering form "
                    "that the user may be answering. Form answers can be:\n"
                    "- Single words or short phrases (e.g. 'AWS', 'SAP', 'Option 2')\n"
                    "- Key-value format (e.g. 'question: AWS', 'platform: Azure')\n"
                    "- Free text descriptions providing additional detail\n"
                    "- Commands like 'skip', 'proceed', 'next', 'all of the above'\n\n"
                    "With an active form, ONLY return 'general' if the message is "
                    "CLEARLY and UNAMBIGUOUSLY a standalone knowledge question "
                    "(e.g. 'What is Kubernetes?', 'Explain microservices architecture', "
                    "'Tell me about React testing best practices'). "
                    "If there is ANY doubt, return 'journey'."
                )
        else:
            system_prompt = (
                "You are a routing classifier for the Reinvention Console. "
                "Determine if the user's message is a request to BUILD or CREATE "
                "a new journey/migration/transformation, or if it is a GENERAL "
                "KNOWLEDGE question that should be answered from enterprise memory.\n\n"
                'JOURNEY-BUILDING (return "journey"):\n'
                "- Requests to build, create, plan, analyze, strategize, or execute a project/journey/transformation\n"
                '- "I want to migrate angular to react"\n'
                '- "Build me a cloud migration journey"\n'
                '- "Create a modernization plan for our Java app"\n'
                '- "Help me plan a data center move"\n'
                "- Requests involving phases, steps, execution, journey planning\n"
                '- Incident resolution requests ("resolve INC12345")\n'
                "- Messages providing business context/data followed by an action request "
                '("analyze", "come up with", "create a project", "design a strategy")\n'
                "- Long messages with detailed requirements or problem statements that expect a plan or solution\n\n"
                'GENERAL / KNOWLEDGE (return "general"):\n'
                "- PURE information-seeking questions with NO action request\n"
                '- "Tell me about life insurance products in Accenture"\n'
                '- "What are the best practices for React testing?"\n'
                '- "Show me training videos for Angular"\n'
                "- Enterprise knowledge queries (products, solutions, assets, offerings)\n"
                "- Industry-specific questions (insurance, banking, healthcare solutions)\n"
                "- Questions about SOPs, policies, documentation, case studies\n"
                '- "What is our cloud strategy?"\n'
                "- Technology comparison or explanation questions\n"
                '- Greetings like "hi", "hello" (these are general/conversational)\n\n'
                "RULES:\n"
                "- Return ONLY valid JSON, no markdown fences, no extra text.\n"
                "- If the message contains business context AND requests an action "
                '(analyze, create, build, come up with, design, plan, assess), it is "journey".\n'
                "- If the user is ONLY asking a QUESTION with no action expected "
                '(what is/tell me/show me/explain), it is "general".\n'
                '- If uncertain, return "journey" (conservative).\n\n'
                "OUTPUT FORMAT (exactly one of):\n"
                '{"intent": "journey"}\n'
                '{"intent": "general"}'
            )

        classifier_model = os.getenv("CLASSIFIER_MODEL") or os.getenv(
            "CHAT_MODEL", "auto"
        )

        # When an active workflow exists, include the last assistant message
        # as context so the classifier understands what the user is responding
        # to (e.g. a context-gathering question).
        # Scan backward past ask-mode replies (no ```json blocks) to find the
        # last journey-builder response — this ensures the classifier sees the
        # form/plan context even after ask-mode exchanges.
        _classifier_messages = [
            ChatMessage(role="system", content=system_prompt),
        ]
        if has_workflow:
            _last_assistant_text = ""
            for _m in reversed(request.messages):
                if _m.role == "assistant" and _m.content:
                    _candidate = (
                        _m.content if isinstance(_m.content, str) else str(_m.content)
                    )
                    # Prefer journey-builder messages (have ```json blocks)
                    if "```" in _candidate and "json" in _candidate.lower():
                        _last_assistant_text = _candidate
                        break
                    # Keep the first assistant message as fallback
                    if not _last_assistant_text:
                        _last_assistant_text = _candidate
            if _last_assistant_text:
                # Include enough context to capture the full form question
                # and options. Forms can be 800+ chars, so use 1500 from the
                # end to ensure the question text is visible to the classifier.
                _classifier_messages.append(
                    ChatMessage(
                        role="assistant",
                        content=_last_assistant_text[-1500:],
                    )
                )

        # Inject conversation summary as additional context when available
        _summary_obj = getattr(request, "conversation_summary", None)
        _summary = _summary_obj.to_context_text() if _summary_obj else None
        _user_content = last_user_text[:1000]
        if _summary:
            _user_content = (
                f"[Conversation Summary]\n{_summary}\n\n"
                f"[Current User Message]\n{_user_content}"
            )

        _classifier_messages.append(
            ChatMessage(role="user", content=_user_content)
        )

        classifier_req = ChatCompletionRequest(
            messages=_classifier_messages,
            model=classifier_model,
            temperature=0.0,
            max_tokens=50,
            stream=False,
        )

        connector = MCPConnector(
            tenant_config=tenant_config,
            include_mcp_tools=False,
        )

        try:
            resp = await connector.chat_completion(classifier_req)
            if not (resp and resp.choices):
                logger.warning(
                    "[MID_JOURNEY_INTENT] Empty response — defaulting to journey"
                )
                return "journey"

            raw = (resp.choices[0].message.content or "").strip()
            # Strip markdown fences if any
            if raw.startswith("```"):
                raw = re.sub(r"^```[a-z]*\n?", "", raw)
                fence_pos = raw.find("```")
                if fence_pos != -1:
                    raw = raw[:fence_pos].strip()
                else:
                    raw = raw.rstrip("`").strip()

            brace_start = raw.find("{")
            brace_end = raw.rfind("}")
            if brace_start == -1 or brace_end == -1:
                logger.warning(
                    "[MID_JOURNEY_INTENT] No JSON found in response: %s", raw[:80]
                )
                return "journey"

            parsed = json.loads(raw[brace_start : brace_end + 1])
            intent = parsed.get("intent", "journey")
            if intent not in ("journey", "general"):
                logger.warning(
                    "[MID_JOURNEY_INTENT] Unknown intent '%s' — defaulting to journey",
                    intent,
                )
                return "journey"

            logger.info(
                "[MID_JOURNEY_INTENT] Classified: %s (msg: %s)",
                intent,
                last_user_text[:80],
            )
            return intent

        except Exception as e:
            logger.warning(
                "[MID_JOURNEY_INTENT] Classification failed: %s — defaulting to journey",
                e,
            )
            return "journey"

    def _extract_workflow_id_from_context(
        self,
        request: ChatCompletionRequest,
        tenant_id: str | None = None,
        conversation_id: str | None = None,
    ) -> str | None:
        """Find the active workflow_id by scanning conversation for markers."""
        return self._form_extractor.extract_workflow_id_from_context(request)

    @staticmethod
    def _extract_goal_from_messages(messages: list) -> str:
        """Return the content of the last user message as the planning goal."""
        return FormMetadataExtractor.extract_goal_from_messages(messages)

    # ── End Cluster 4 helpers ─────────────────────────────────────────────────

    def _detect_completed_execution_in_context(
        self, request: ChatCompletionRequest
    ) -> bool:
        """Returns True when conversation history contains evidence of completed execution."""
        return self._intent_detector.detect_completed_execution_in_context(request)

    def _extract_matching_payload(self, messages) -> dict | None:
        """Extract agent-matching payload from any message."""
        return self._form_extractor.extract_matching_payload(messages)

    def _try_extract_plan_steps(self, content: str) -> list[dict] | None:
        """Detect if the LLM output looks like a structured plan with phases/steps."""
        return self._plan_parser.try_extract_plan_steps(content)

    @staticmethod
    def _strip_plan_markdown(content: str) -> str:
        """Remove markdown plan hierarchy from LLM response.

        Note: total_content (what this receives) contains only prose text from the
        LLM delta stream. JSON code blocks go through a separate SSE path and are
        NOT present here, so we strip from the plan heading to end-of-content.
        """
        # Match the start of a markdown plan section:
        # "- **Phase 1:" or "**Phase 1:" (with or without leading bullet)
        plan_start = re.search(
            r"\n(?:- )?\*\*Phase[\s:]",
            content,
            re.IGNORECASE,
        )
        # Fallback: detect "- Activity N:" or "- Step N:" bullet lists
        if not plan_start:
            plan_start = re.search(
                r"\n\s{0,6}[-*] (?:Activity|Step) \d+[:\.]",
                content,
                re.IGNORECASE,
            )

        if plan_start is None:
            return content  # No markdown plan found — nothing to strip

        intro = content[: plan_start.start()].rstrip()

        # If a code fence appears AFTER the plan heading, keep intro + from fence.
        # (Rare case where JSON is somehow in total_content.)
        code_fence_pos = content.find("```", plan_start.start())
        if code_fence_pos > plan_start.start():
            remainder = content[code_fence_pos:]
            return (intro + "\n\n" + remainder) if intro else remainder

        # No code fence after plan — strip markdown plan to end of content.
        # Frontend renders the plan from EXECUTION_PAYLOAD in the logger/IH event.
        return intro

    @staticmethod
    def _filter_plan_events(events: list[str]) -> list[str]:
        """Filter buffered SSE events to remove plan markdown content lines.

        Scans line-level content events. On detecting a plan section header
        (Phase / Activity / Step), suppresses that event and all subsequent
        content events. Non-content events (metadata, logger, etc.) are always
        kept so the EXECUTION_PAYLOAD and other signals are preserved.
        """
        in_plan = False
        filtered: list[str] = []

        for evt in events:
            if not evt.startswith("data: "):
                filtered.append(evt)
                continue

            data_str = evt[6:].strip()
            if not data_str or data_str == "[DONE]":
                filtered.append(evt)
                continue

            try:
                evt_data = json.loads(data_str)
            except (ValueError, KeyError):
                filtered.append(evt)
                continue

            if evt_data.get("type") != "content":
                # Always keep non-content events (metadata, logger/IH, etc.)
                filtered.append(evt)
                continue

            line = evt_data.get("content", "")
            stripped_line = line.strip()

            if not in_plan:
                # Detect plan section start — cover all model formats:
                #   - **Phase 1:   (Claude / GPT bullet bold)
                #   - **Phase 1**  (bold without colon)
                #   ## Phase 1:   (heading syntax)
                #   - Activity 1: (no Phase heading, direct Activity list)
                #   - Step 1:
                if (
                    re.search(r"^-?\s*\*\*Phase[\s:\*]", stripped_line, re.IGNORECASE)
                    or re.search(r"^#{1,4}\s+Phase[\s:]", stripped_line, re.IGNORECASE)
                    or re.search(
                        r"^-\s+(?:Activity|Step)\s+\d+[:\.]",
                        stripped_line,
                        re.IGNORECASE,
                    )
                ):
                    in_plan = True

            if not in_plan:
                filtered.append(evt)
            # else: drop — it's part of the plan markdown the model emitted

        return filtered

    def _extract_context_gathering(
        self,
        content: str,
        *,
        suppress_repo_questions: bool = False,
        suppress_system_questions: bool = False,
    ) -> dict | None:
        """Extract CONTEXT_GATHERING form metadata from LLM response content."""
        return self._form_extractor.extract_context_gathering(
            content,
            suppress_repo_questions=suppress_repo_questions,
            suppress_system_questions=suppress_system_questions,
        )

    def _extract_step_refining(self, content: str) -> dict | None:
        """Extract STEP_REFINING form metadata from LLM response content."""
        return self._form_extractor.extract_step_refining(content)

    def _extract_project_init_response(self, content: str) -> dict | None:
        """Extract PROJECT_INIT_RESPONSE metadata from LLM response content."""
        return self._form_extractor.extract_project_init_response(content)

    def _extract_conversation_title(self, content: str) -> dict | None:
        """Extract CONVERSATION_TITLE metadata from LLM response content."""
        return self._form_extractor.extract_conversation_title(content)

    async def _emit_proven_journey_preview(
        self,
        request: ChatCompletionRequest,
        tenant_config: "TenantConfig",
        tenant_id: str,
        transaction_id: str,
    ) -> AsyncIterator[str]:
        """
        Proactively call generate_new_workflow MCP at CTA stage and emit a
        proven_journey_preview SSE event for Canvas to display in the left panel.

        This fires automatically after Stage 3 streaming ends when the BUTTON_GROUP
        CTA (MethodOne / Custom) is detected. It gives the user a live preview of
        proven steps BEFORE they make any selection, so they can make an informed
        choice. The result is also cached so the MethodOne path can reuse it.
        """
        conversation_id = request.conversation_id or request.chat_id or "unknown"
        logger.info(
            f"[PREVIEW] Starting proven_journey_preview call — conversation: {conversation_id}"
        )

        try:
            context_str = self._build_basic_context_string(request.messages)
            logger.info(f"[PREVIEW] Query context: {context_str[:200]}")

            executor = MCPExecutor(
                litellm_proxy_url=tenant_config.litellm_proxy_url,
                allowed_server_ids=tenant_config.mcp_server_urls,
                # api_key intentionally omitted — resolved via MCP_API_KEY env var
            )
            mcp_result = await asyncio.wait_for(
                executor.call("generate_new_workflow", {"query": context_str}),
                timeout=20.0,
            )

            # Normalise result into a steps list
            workflow_data = mcp_result.get("workflow", mcp_result)
            steps: list = []
            if isinstance(workflow_data, dict):
                steps = workflow_data.get(
                    "steps", workflow_data.get("workflow_steps", [])
                )
            elif isinstance(workflow_data, list):
                steps = workflow_data

            # Normalise step keys from MCP format to what the Canvas renderer expects.
            # MCP returns: "Step No.", "Step Name\n" (note trailing newline in key), "Description"
            # Canvas renderProvenJourneyPreview reads: step_number, step_name, description
            def _normalise_step(raw: dict, idx: int) -> dict:
                # Key for step name may have trailing whitespace/newline — strip all variants
                raw_name = (
                    raw.get("Step Name\n")
                    or raw.get("Step Name")
                    or raw.get("step_name")
                    or raw.get("stepName")
                    or raw.get("name")
                    or raw.get("title")
                    or "Step"
                )
                raw_num = (
                    raw.get("Step No.")
                    or raw.get("step_number")
                    or raw.get("stepNumber")
                    or raw.get("step_num")
                    or (idx + 1)
                )
                raw_desc = (
                    raw.get("Description")
                    or raw.get("description")
                    or raw.get("step_description")
                    or ""
                )
                return {
                    "step_number": str(raw_num)
                    .replace("Step:", "")
                    .replace("Step :", "")
                    .strip(),
                    "step_name": str(raw_name).strip(),
                    "description": str(raw_desc).strip(),
                }

            normalised_steps = (
                [_normalise_step(s, i) for i, s in enumerate(steps)] if steps else []
            )

            # Cache so MethodOne selection can reuse without a second MCP round-trip
            self._preview_cache[conversation_id] = {
                "steps": normalised_steps,
                "raw": mcp_result,
                "context_used": context_str,
            }
            # Evict oldest entries if cache exceeds max size
            while len(self._preview_cache) > self._preview_cache_max:
                self._preview_cache.popitem(last=False)

            logger.info(
                f"[PREVIEW] MCP returned {len(normalised_steps)} steps — emitting proven_journey_preview"
            )
            preview_event = {
                "type": "proven_journey_preview",
                "is_preview": True,
                "source": "generate_new_workflow",
                "steps": normalised_steps,
                "conversation_id": conversation_id,
                "context_used": context_str,
            }
            yield f"data: {json.dumps(preview_event)}\n\n"

        except TimeoutError:
            logger.warning(
                f"[PREVIEW] MCP preview timed out for conversation: {conversation_id}"
            )
            timeout_event = {
                "type": "proven_journey_preview",
                "is_preview": True,
                "steps": [],
                "error": "Preview timed out — steps will load after you select Proven Journey",
            }
            yield f"data: {json.dumps(timeout_event)}\n\n"
        except Exception as exc:
            logger.error(
                f"[PREVIEW] Failed to fetch proven journey preview: {exc}",
                exc_info=True,
            )
            error_event = {
                "type": "proven_journey_preview",
                "is_preview": True,
                "steps": [],
                "error": str(exc),
            }
            yield f"data: {json.dumps(error_event)}\n\n"

    def _build_basic_context_string(self, messages: list) -> str:
        """Build a light context string from conversation history."""
        return self._form_extractor.build_basic_context_string(messages)

    async def _is_journey_approach_selection(
        self, request: ChatCompletionRequest, tenant_config=None
    ) -> bool:
        """Detect if the latest message is a Journey Approach form submission."""
        return await self._intent_detector.is_journey_approach_selection(
            request, tenant_config
        )

    async def _parse_workflow_plan_from_content(
        self,
        content: str,
        tenant_id: str,
        on_parsing_event: Callable[[str, dict], Awaitable[None]] | None = None,
        active_skill: str | None = None,
        matching_flags: dict | None = None,
    ) -> dict | None:
        """Parse LLM text to detect a workflow plan and assign agents."""
        return await self._plan_parser.parse_workflow_plan_from_content(
            content, tenant_id, on_parsing_event, active_skill=active_skill,
            matching_flags=matching_flags,
        )

    def _construct_narrative_with_real_agents(
        self,
        llm_content: str,
        execution_payload: dict,
    ) -> str:
        """Reconstruct LLM response with cleaned execution payload JSON."""
        return self._plan_parser.construct_narrative_with_real_agents(
            llm_content, execution_payload
        )

    async def _match_agent_for_context_event(
        self,
        context_event: dict,
        tenant_id: str,
        model: str,
        accumulated_matches: list,
    ) -> dict:
        """Run agent matching for the step described in a context event."""
        return await self._plan_parser.match_agent_for_context_event(
            context_event, tenant_id, model, accumulated_matches
        )

    async def _convert_response_to_stream(
        self,
        response: ChatCompletionResponse,
        tenant_id: str,
        transaction_id: str | None,
        product_caller: str | None,
        model: str,
        chat_id: str | None = None,
        conversation_messages: list | None = None,
        active_skill: str | None = None,
    ) -> AsyncIterator[str]:
        """
        Convert a ChatCompletionResponse to SSE stream chunks
        Used for agentic mode responses that need to be streamed to client

        Args:
            response: The completed chat response from orchestrator
            tenant_id: Tenant identifier
            transaction_id: Transaction ID
            product_caller: Product caller identifier
            model: Model name
            chat_id: Chat ID from client for tracking
            conversation_messages: Conversation history for stateless step tracking

        Yields:
            SSE formatted chunks
        """
        import time
        import uuid

        from helpers.journey_context_tracker import JourneyContextTracker

        session_id = str(uuid.uuid4())
        start_time = time.time()
        chunk_index = 0
        content = ""

        # ✅ Check step-wise matching flag
        step_wise_matching = (
            os.getenv("STEP_WISE_AGENT_MATCHING", "false").lower() == "true"
        )

        # ✅ Initialize accumulator for per-step agent matches
        accumulated_matches = []

        # Send stream_start event
        start_event = EventBuilder.create_stream_start_event(
            tenant_id=tenant_id,
            transaction_id=transaction_id,
            product_caller=product_caller,
            session_id=session_id,
            model=model,
            chat_id=chat_id,
            timestamp=start_time,
            agentic_mode=True,
        )
        yield f"data: {json.dumps(start_event)}\n\n"

        # ✅ Emit journey context event at START (stateless - based on conversation history)
        # Track initial step context (will emit at end only)
        initial_step = None
        initial_context_event = (
            JourneyContextTracker.get_current_step_from_conversation(
                conversation_messages or []
            )
        )
        if initial_context_event:
            initial_step = initial_context_event.get("current_step")
            logger.info(
                f"Initial journey context detected: Step {initial_context_event.get('current_step')} - "
                f"{initial_context_event.get('step_name')}"
            )

        # Extract content from response
        if response.choices and len(response.choices) > 0:
            choice = response.choices[0]
            content = choice.message.content if choice.message else ""

            # Build the hidden execution payload block (sent as a single
            # event AFTER the visible content — never streamed word-by-word).
            hidden_payload_block = ""
            if (
                response.agentic_metadata
                and response.agentic_metadata.execution_payload
                and not step_wise_matching
            ):
                execution_payload = response.agentic_metadata.execution_payload
                payload_json = json.dumps(execution_payload, indent=2)
                hidden_payload_block = (
                    f"\n\n<!-- EXECUTION_PAYLOAD\n```json\n{payload_json}\n```\n-->"
                )
                logger.info(
                    "Appended execution payload to assistant message for future retrieval (bulk matching mode)"
                )
            elif step_wise_matching:
                logger.info(
                    "STEP_WISE_AGENT_MATCHING=true — skipping initial payload append. "
                    "Payload will be constructed and embedded at stream end from accumulated matches."
                )

            if content:
                import re

                # Transform content: remove ** from Step lines but keep ** for Phase
                content = re.sub(r"\*\*(Step\s+\d+:[^*]+)\*\*", r"\1", content)
                content = re.sub(r"\*\*Step(\s)", r"Step\1", content)
                content = re.sub(r"\*\*Step:", r"Step:", content)
                content = re.sub(r"(\w)\*\*(\s*[—\-\.])", r"\1\2", content)
                content = re.sub(
                    r"(\w)\*\*(\s*$)", r"\1\2", content, flags=re.MULTILINE
                )

                # Stream visible content in line-based chunks for smooth UX
                # without flooding the browser with thousands of tiny events.
                lines = content.split("\n")
                for line_idx, line in enumerate(lines):
                    chunk_text = line + ("\n" if line_idx < len(lines) - 1 else "")
                    if not chunk_text:
                        continue
                    chunk_event = {
                        "id": f"chatcmpl-{session_id}-{chunk_index}",
                        "object": "chat.completion.chunk",
                        "created": int(start_time),
                        "model": model,
                        "choices": [
                            {
                                "index": 0,
                                "delta": {
                                    "role": "assistant" if chunk_index == 0 else None,
                                    "content": chunk_text,
                                },
                                "finish_reason": None,
                            }
                        ],
                        "metadata": MetadataBuilder(
                            tenant_id=tenant_id,
                            transaction_id=transaction_id,
                            model=model,
                            session_id=session_id,
                        )
                        .for_streaming(
                            chunk_index=chunk_index,
                            elapsed_ms=int((time.time() - start_time) * 1000),
                        )
                        .for_agentic(agentic_mode=True)
                        .build(),
                    }
                    yield f"data: {json.dumps(chunk_event)}\n\n"
                    chunk_index += 1

                # Send the hidden payload as a SINGLE event (not streamed
                # word-by-word) so the browser doesn't choke on it.
                if hidden_payload_block:
                    payload_event = {
                        "id": f"chatcmpl-{session_id}-{chunk_index}",
                        "object": "chat.completion.chunk",
                        "created": int(start_time),
                        "model": model,
                        "choices": [
                            {
                                "index": 0,
                                "delta": {"content": hidden_payload_block},
                                "finish_reason": None,
                            }
                        ],
                        "metadata": MetadataBuilder(
                            tenant_id=tenant_id,
                            transaction_id=transaction_id,
                            model=model,
                            session_id=session_id,
                        )
                        .for_streaming(
                            chunk_index=chunk_index,
                            elapsed_ms=int((time.time() - start_time) * 1000),
                        )
                        .for_agentic(agentic_mode=True)
                        .build(),
                    }
                    yield f"data: {json.dumps(payload_event)}\n\n"
                    chunk_index += 1

                    # Keep full content available for downstream context tracking
                    content += hidden_payload_block

                # Send final chunk with finish_reason
                final_chunk = {
                    "id": f"chatcmpl-{session_id}-{chunk_index}",
                    "object": "chat.completion.chunk",
                    "created": int(start_time),
                    "model": model,
                    "choices": [
                        {
                            "index": 0,
                            "delta": {},
                            "finish_reason": choice.finish_reason or "stop",
                        }
                    ],
                    "metadata": MetadataBuilder(
                        tenant_id=tenant_id,
                        transaction_id=transaction_id,
                        model=model,
                        session_id=session_id,
                    )
                    .for_streaming(
                        chunk_index=chunk_index,
                        elapsed_ms=int((time.time() - start_time) * 1000),
                    )
                    .for_agentic(agentic_mode=True)
                    .build(),
                }
                yield f"data: {json.dumps(final_chunk)}\n\n"

        # Send agentic metadata if present
        if response.agentic_metadata:
            agentic_event = {
                "type": "agentic_metadata",
                "state": response.agentic_metadata.state,
                "turn_count": response.agentic_metadata.turn_count,
                "conversation_id": response.agentic_metadata.conversation_id,
                "message": response.agentic_metadata.message,
                "pending_tool_calls": (
                    [
                        opt.model_dump()
                        for opt in response.agentic_metadata.pending_tool_calls
                    ]
                    if response.agentic_metadata.pending_tool_calls
                    else None
                ),
                "execution_payload": getattr(
                    response.agentic_metadata, "execution_payload", None
                ),
                "metadata": MetadataBuilder(
                    tenant_id=tenant_id,
                    transaction_id=transaction_id,
                    session_id=session_id,
                )
                .for_streaming(elapsed_ms=int((time.time() - start_time) * 1000))
                .for_agentic(
                    agentic_state=response.agentic_metadata.state,
                    turn_count=response.agentic_metadata.turn_count,
                    conversation_id=response.agentic_metadata.conversation_id,
                )
                .build(),
            }
            yield f"data: {json.dumps(agentic_event)}\n\n"

        # Check if agents were assigned to steps (journey created)
        has_execution_payload = (
            response.agentic_metadata
            and hasattr(response.agentic_metadata, "execution_payload")
            and response.agentic_metadata.execution_payload is not None
        )
        has_agent_matches = (
            has_execution_payload
            and response.agentic_metadata.execution_payload.get("matches")
        )

        # If journey created with agent assignments, emit journey_created event
        if has_agent_matches:
            matches = response.agentic_metadata.execution_payload.get("matches", [])
            total_steps = len(matches)

            journey_created_event = {
                "type": "journey_created",
                "timestamp": datetime.utcnow().isoformat(),
                "message": f"Journey created with {total_steps} steps and agent assignments",
                "total_steps": total_steps,
                "strategy": response.agentic_metadata.execution_payload.get(
                    "strategy", "hybrid-llm-a2a-matching"
                ),
                "metadata": MetadataBuilder(
                    tenant_id=tenant_id,
                    transaction_id=transaction_id,
                    session_id=session_id,
                )
                .for_streaming(
                    chunk_index=chunk_index,
                    elapsed_ms=int((time.time() - start_time) * 1000),
                )
                .build(),
            }
            yield f"data: {json.dumps(journey_created_event)}\n\n"

        # ── Step 1: Determine context_event_to_emit (step num / name / desc only) ──
        context_event_to_emit = None

        if content and initial_step is not None:
            final_step_data = JourneyContextTracker._find_latest_step_in_text(content)
            if final_step_data:
                final_step_num = final_step_data.get("step_num")
                final_step_num = final_step_data.get("step_num")
                if final_step_num:
                    context_event_to_emit = {
                        "type": "journey_building_context",
                        "current_step": final_step_num,
                        "step_name": final_step_data.get("step_name"),
                        "step_full_name": f"Step {final_step_num}: {final_step_data.get('step_name')}",
                    }
                    if final_step_data.get("step_description"):
                        context_event_to_emit["step_description"] = final_step_data.get(
                            "step_description"
                        )
                    if final_step_data.get("phase_num") is not None:
                        context_event_to_emit["phase_num"] = final_step_data[
                            "phase_num"
                        ]
                    if final_step_data.get("phase_name"):
                        context_event_to_emit["phase_name"] = final_step_data[
                            "phase_name"
                        ]

                    if final_step_num != initial_step:
                        logger.info(
                            f"LLM moved to new step - will emit updated context: Step {final_step_num} - "
                            f"{final_step_data.get('step_name')}"
                        )
                    else:
                        logger.info(
                            f"LLM stayed on same step - will emit refreshed context: Step {final_step_num} - "
                            f"{final_step_data.get('step_name')}"
                        )
                else:
                    context_event_to_emit = initial_context_event
                    logger.info(
                        f"Step number not parseable - falling back to initial context: "
                        f"Step {initial_step} - {initial_context_event.get('step_name')}"
                    )
            else:
                context_event_to_emit = initial_context_event
                logger.info(
                    f"No step found in LLM response - falling back to initial context: "
                    f"Step {initial_step} - {initial_context_event.get('step_name')}"
                )
        elif initial_context_event:
            context_event_to_emit = initial_context_event
            logger.info(
                f"No content to analyse - emitting initial context: "
                f"Step {initial_step} - {initial_context_event.get('step_name')}"
            )

        # ── Step 2: Agent matching (gated by STEP_WISE_AGENT_MATCHING flag) ──
        if (
            step_wise_matching
            and context_event_to_emit
            and context_event_to_emit.get("current_step")
        ):
            context_event_to_emit = await self._match_agent_for_context_event(
                context_event=context_event_to_emit,
                tenant_id=tenant_id,
                model=model,
                accumulated_matches=accumulated_matches,
            )

        # ── Step 3: Emit the final context event (once at end) ──
        if context_event_to_emit:
            yield f"data: {json.dumps(context_event_to_emit)}\n\n"

        # ── Step 4: Check for CONTEXT_GATHERING form metadata and emit as separate event ──
        if content:
            _suppress_repo = active_skill == "itsm_engineering"
            _suppress_system = active_skill == "itsm_engineering"
            context_gathering_event = self._extract_context_gathering(
                content,
                suppress_repo_questions=_suppress_repo,
                suppress_system_questions=_suppress_system,
            )
            if context_gathering_event:
                yield f"data: {json.dumps(context_gathering_event)}\n\n"
                logger.info("Emitted context_gathering event with form fields")

            # ── Step 4b: Check for STEP_REFINING form metadata and emit as separate event ──
            step_refining_event = self._extract_step_refining(content)
            if step_refining_event:
                yield f"data: {json.dumps(step_refining_event)}\n\n"
                logger.info("Emitted step_refining event with form fields")

            # ── Step 4c: Check for PROJECT_INIT_RESPONSE and emit as separate event ──
            # (LLM asks plain text question, user answers, LLM emits hidden field)
            project_init_response_event = self._extract_project_init_response(content)
            if project_init_response_event:
                yield f"data: {json.dumps(project_init_response_event)}\n\n"
                logger.info(
                    f"Emitted project_init_response event: {project_init_response_event.get('project_init')}"
                )

            # ── Step 4d: Check for CONVERSATION_TITLE and emit as separate event ──
            conversation_title_event = self._extract_conversation_title(content)
            if conversation_title_event:
                yield f"data: {json.dumps(conversation_title_event)}\n\n"
                logger.info(
                    f"Emitted conversation_title event: {conversation_title_event.get('title')}"
                )

        # Send stream_end event using EventBuilder for consistency
        end_event = EventBuilder.create_stream_end_event(
            tenant_id=tenant_id,
            transaction_id=transaction_id,
            product_caller=product_caller,
            session_id=session_id,
            is_task_complete=True,
            task_name=TaskType.CONVERSATION,  # Always conversation for agentic chat
            task_response=TaskResponse.LLM,
            tool_details=None,
            total_chunks=chunk_index,
            total_time_ms=int((time.time() - start_time) * 1000),
            total_characters=len(content) if content else 0,
            agentic_mode=True,
            agentic_state=(
                response.agentic_metadata.state if response.agentic_metadata else None
            ),
        )
        yield f"data: {json.dumps(end_event)}\n\n"
        yield "data: [DONE]\n\n"
