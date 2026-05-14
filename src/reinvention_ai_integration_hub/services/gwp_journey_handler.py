"""
GWP Journey Handler

Owns the S3 (GWP) path from classification through context preparation:

  Gate 2 — classify():
    If scope bucket is S3 and workflow is not yet stamped GENWIZARD_PROXY,
    call intent_detector.detect_gwp_task_type(), stamp the workflow, and save.
    Returns the (possibly updated) workflow object.

  Gate 3 — resolve_workspace():
    For the first planning turn of a non-greenfield GWP workflow:
    - Files already attached → persist source_code on wf and proceed (returns None).
    - GitHub URL in message history → emit clone_repo action, halt (returns SSE chunks).
    - No URL, no files → emit scan_workspace action, halt (returns SSE chunks).

  prepare_context():
    GWP-specific context preparation before PlanningStreamHandler runs.
    Runs GWP synthesis via ContextBuilderService (skip_em_sources=True),
    then process_documents + inject_passthrough_prompt.
    No scoping injection, no M1 anchors, no ask handoff — those are S2-only.

Gate 1 (subsequent-turn bypass for APPROVED/COMPLETE workflows) is 10 lines and
remains inline in journey_builder_service.py.
"""

from __future__ import annotations

import json
import logging
import re
from collections.abc import AsyncIterator
from datetime import datetime
from typing import TYPE_CHECKING

from core.planning_orchestrator import (
    EVENT_STATUS_THINKING,
    MSG_CLONING_REPO,
    MSG_RESOLVING_WORKSPACE,
    STATUS_STARTED,
    build_agent_activity_event,
    format_sse,
)
from models.intent_schema import GWPSchema
from models.planning import WorkflowType
from services.intent_classifier import IntentClassifier
from services.scoping_session import ScopeBucket
from services.context_builder_service import detect_journey_phase
from services.document_processor import DocumentProcessor

if TYPE_CHECKING:
    from models.chat_completion import ChatCompletionRequest
    from models.context_builder import ContextBuildResult
    from models.tenant_config import TenantConfig
    from services.context_builder_service import ContextBuilderService
    from services.conversation_intent_detector import ConversationIntentDetector
    from services.document_processor import DocumentProcessor as DocumentProcessorType
    from services.planning_service import PlanningService
    from services.scoping_session import ScopingSession

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# GitHub URL helpers
# ---------------------------------------------------------------------------

_GITHUB_URL_RE = re.compile(r"https?://github\.com/[^\s'\"<>]+")


def _extract_github_url(text: str) -> str | None:
    """Return the first GitHub URL found in *text*, stripping a trailing .git suffix."""
    match = _GITHUB_URL_RE.search(text)
    if not match:
        return None
    return re.sub(r"\.git$", "", match.group(0))


# ---------------------------------------------------------------------------
# Handler
# ---------------------------------------------------------------------------


class GWPJourneyHandler:
    """Handles the full S3 (GWP) path: classification, workspace resolution, context prep."""

    def __init__(
        self,
        intent_detector: ConversationIntentDetector,
        context_builder: ContextBuilderService,
        doc_processor: DocumentProcessorType,
    ) -> None:
        self._intent_detector = intent_detector
        self._intent_classifier = IntentClassifier()
        self._context_builder = context_builder
        self._doc_processor = doc_processor
        self._context_result: ContextBuildResult | None = None
        # Stores the GWPSchema from the most recent classify() call so that
        # get_blocking_question() and prepare_context() can read it.
        self._gwp_schema: GWPSchema | None = None

    def get_context_result(self) -> ContextBuildResult | None:
        """Return the context result from the most recent prepare_context() call."""
        return self._context_result

    def get_gwp_schema(self) -> GWPSchema | None:
        """Return the GWPSchema from the most recent classify() call."""
        return self._gwp_schema

    def get_blocking_question(self) -> str | None:
        """Return the next clarifying question to ask the user, or None if ready to plan.

        Called by JourneyBuilderService after classify(). If a question is
        returned the caller should yield it as a chat message and halt the turn.
        """
        if self._gwp_schema is None or self._gwp_schema.detail is None:
            return "What would you like to build or change? Please describe your software task."
        return self._gwp_schema.detail.first_missing_blocking_field()

    async def classify(
        self,
        *,
        wf,
        last_user_msg: str,
        tenant_config: TenantConfig,
        scope_session: ScopingSession | None,
        planning_svc: PlanningService,
        is_source_allowed_fn,
        conversation_messages: list | None = None,
    ):
        """Gate 2: Classify the GWP intent and stamp the workflow.

        On the first turn (workflow not yet GENWIZARD_PROXY): full classify + save.
        On follow-up blocking-fill turns (plan is None, already GENWIZARD_PROXY):
          re-run the classifier with conversation context so short answers like
          'GitHub' or 'local' are understood. Does NOT re-save gwp_task_type.
        On planning/execution turns (plan is not None): skip entirely.

        Returns the (possibly updated) workflow object.
        """
        _already_gwp = wf.workflow_type == WorkflowType.GENWIZARD_PROXY

        # Skip entirely once planning has started — avoids re-classifying on
        # every approval / execution turn.
        if _already_gwp and wf.plan is not None:
            return wf

        # Scope must be S3 for either path below.
        if scope_session is None or scope_session.bucket != ScopeBucket.S3:
            return wf

        # Entitlement check — only needed once (first turn).
        if not _already_gwp and not is_source_allowed_fn("GenWizardProxy"):
            logger.info(
                "[GENWIZARD_PROXY] Tenant not entitled to GenWizardProxy "
                "— treating workflow %s as out-of-domain",
                wf.id,
            )
            scope_session.mark_out_of_domain(
                "Code migration and modernisation capabilities are not enabled for your "
                "organisation. Please contact your administrator if you believe this is "
                "incorrect, or try rephrasing your request around a supported area such "
                "as cloud migration, mainframe modernisation, or SAP implementation."
            )
            return wf

        # Run the intent classifier with full conversation context so follow-up
        # answers ('GitHub', 'local', a pasted URL) are understood correctly.
        _schema = await self._intent_classifier.classify_gwp(
            last_user_msg, tenant_config, context_messages=conversation_messages
        )
        self._gwp_schema = _schema
        _gwp_task_type = _schema.task_type or "migration"  # safe fallback keeps Gate 3 active
        logger.info(
            "[INTENT_CLASSIFIER] Workflow %s classified as task_type=%s detail=%s",
            wf.id,
            _gwp_task_type,
            type(_schema.detail).__name__ if _schema.detail else "None",
        )

        if not _already_gwp:
            # First time — stamp workflow type and save.
            wf = wf.model_copy(
                update={
                    "workflow_type": WorkflowType.GENWIZARD_PROXY,
                    "gwp_task_type": _gwp_task_type,
                    "updated_at": datetime.utcnow(),
                }
            )
            planning_svc._save(wf)
        return wf

    async def resolve_workspace(
        self,
        *,
        request: ChatCompletionRequest,
        wf,
        last_user_msg: str,
        planning_svc: PlanningService,
    ) -> AsyncIterator[str] | None:
        """Gate 3: Workspace / repo resolution for the first GWP planning turn.

        Returns an async iterator of SSE strings to yield-and-return when the
        turn must be halted, or ``None`` when planning should proceed normally.

        Greenfield tasks skip this gate entirely.
        """
        if (
            wf.workflow_type != WorkflowType.GENWIZARD_PROXY
            or wf.plan is not None
            or wf.gwp_task_type == "greenfield"
        ):
            return None

        _files_attached = bool(getattr(request, "source_code", None))

        if _files_attached:
            # Case 3: Files already attached — persist and proceed.
            # Checked FIRST to avoid infinite clone_repo loops when the
            # original message still contains a GitHub URL.
            wf.source_code = getattr(request, "source_code", None)
            planning_svc._save(wf)
            logger.info(
                "[GENWIZARD_PROXY] Stored %d source file(s) in workflow %s for executor use.",
                len(wf.source_code) if wf.source_code else 0,
                wf.id,
            )
            logger.info(
                "[GENWIZARD_PROXY] Files attached for workflow %s — proceeding to LLM planning.",
                wf.id,
            )
            return None

        _github_url = _extract_github_url(last_user_msg) or next(
            (
                _extract_github_url(m.content)
                for m in reversed(request.messages)
                if m.role == "user" and _extract_github_url(m.content or "")
            ),
            None,
        )

        if _github_url:
            # Case 1: GitHub URL present, no files — notify FE to clone, then halt.
            logger.info(
                "[GENWIZARD_PROXY] GitHub URL detected for workflow %s "
                "— emitting workspace_action:clone_repo and halting turn.",
                wf.id,
            )
            _clone_event = build_agent_activity_event(
                event_status=EVENT_STATUS_THINKING,
                event_message=MSG_CLONING_REPO,
                status=STATUS_STARTED,
                workflow_id=wf.id,
                extra_data={
                    "workspace_action": {
                        "action": "clone_repo",
                        "workflow_id": wf.id,
                        "url": _github_url,
                    }
                },
            )
            logger.info(
                "[SSE_EMIT] workspace_action:clone_repo (via agent_activity/Thinking) "
                "— workflow=%s url=%s",
                wf.id,
                _github_url,
            )
            return _halt_with_events([format_sse(_clone_event), "data: [DONE]\n\n"])

        # Case 2: No URL, no files — ask FE to resolve workspace first.
        logger.info(
            "[GENWIZARD_PROXY] No files attached for workflow %s "
            "— emitting workspace_action:scan_workspace and halting turn.",
            wf.id,
        )
        _scan_event = build_agent_activity_event(
            event_status=EVENT_STATUS_THINKING,
            event_message=MSG_RESOLVING_WORKSPACE,
            status=STATUS_STARTED,
            workflow_id=wf.id,
            extra_data={
                "workspace_action": {
                    "action": "scan_workspace",
                    "workflow_id": wf.id,
                }
            },
        )
        logger.info(
            "[SSE_EMIT] workspace_action:scan_workspace (via agent_activity/Thinking) "
            "— workflow=%s",
            wf.id,
        )
        return _halt_with_events([format_sse(_scan_event), "data: [DONE]\n\n"])

    async def prepare_context(
        self,
        *,
        request: ChatCompletionRequest,
        wf,
        tenant_config: TenantConfig,
        transaction_id: str | None,
        product_caller: str | None,
        subject_token: str | None,
        skill_already_injected: bool,
    ) -> AsyncIterator[str]:
        """S3 context preparation before PlanningStreamHandler runs.

        Runs GWP plan synthesis via ContextBuilderService (EM sources skipped,
        only the GenWizardProxy static synthesizer runs), then document
        processing and skill injection.

        No scoping injection, M1 anchors, or ask-handoff — those are S2-only.
        Yields nothing on the normal path (no SSE events to emit here).
        """
        self._context_result = None

        _journey_phase = detect_journey_phase(
            replan_mode=False,
            workflow=wf,
            messages=request.messages,
        )
        if self._context_builder.should_retrieve(_journey_phase):
            try:
                _context_result = await self._context_builder.build_context_with_metadata(
                    messages=request.messages,
                    phase=_journey_phase,
                    subject_token=subject_token,
                    tenant_config=tenant_config,
                    transaction_id=transaction_id,
                    product_caller=product_caller,
                    skip_em_sources=True,  # S3: bypass EM, route to GWP synthesizer only
                    allowed_context_sources=request.allowed_context_sources,
                )
                if _context_result.formatted_context:
                    DocumentProcessor.inject_journey_context(
                        request, _context_result.formatted_context
                    )
                    logger.info(
                        "[CONTEXT_BUILDER] GWP context injected — phase=%s, chars=%d",
                        _journey_phase.value,
                        len(_context_result.formatted_context),
                    )
                self._context_result = _context_result
            except Exception as exc:
                logger.error(
                    "[CONTEXT_BUILDER] GWP synthesis failed for phase=%s: %s",
                    _journey_phase.value,
                    exc,
                    exc_info=True,
                )
                if not self._context_builder.config.fallback_to_llm_only:
                    raise
                logger.warning("[CONTEXT_BUILDER] GWP falling back to LLM-only")

        await self._doc_processor.process_documents(request, tenant_config, subject_token)
        if not skill_already_injected:
            self._doc_processor.inject_passthrough_prompt(request)

        # No SSE events on normal path — return immediately.
        return
        yield  # make this an async generator


async def _halt_with_events(chunks: list[str]) -> AsyncIterator[str]:
    """Wrap a list of SSE strings as an async iterator for the caller to yield-and-return."""
    for chunk in chunks:
        yield chunk
