"""
Context Builder Service — Enterprise Memory RAG retrieval for journey planning.

Retrieves journey plan context from one or more Enterprise Memory collections
before the LLM call so the model can synthesise grounded plans.

Key design decisions:
  - Configuration-driven: collections, priorities, and phase triggers are
    defined in ``config/context_builder_config.json``.
  - Phase-aware: only fires on configured journey phases (indicative / refined)
    and stays silent during context-gathering Q&A, replans, etc.
  - Auth: reuses the existing Keycloak OBO token exchange in ``auth/keycloak.py``.
  - Separate from DocumentRetrievalService: that service retrieves user-uploaded
    docs by ingestion_id; this service performs open semantic search across
    entire EM collections with no ingestion_id.
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import re
import time
import uuid
from collections import OrderedDict
from datetime import datetime, timezone
from pathlib import Path
from typing import TYPE_CHECKING, Optional
from urllib.parse import urlparse

import aiohttp

from models.context_builder import (
    AskModeResult,
    ChatContext,
    ContextBuilderConfig,
    ContextBuildResult,
    ContextSourceConfig,
    JourneyPhase,
    ProjectContext,
    RetrievalStrategy,
    RetrievedContext,
)

from models.planning import WorkflowState

if TYPE_CHECKING:
    from models.chat_completion import ChatMessage
    from models.planning import Workflow
    from models.tenant_config import TenantConfig

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Config loading
# ---------------------------------------------------------------------------

_ENV_VAR_PATTERN = re.compile(r"\$\{(\w+)\}")

# When MOCK_CONFIG=true the Context Builder config is read from the local JSON
# file (config/context_builder_config.json); otherwise it is loaded from the
# Postgres/RDS tables (ih_context_builder_configs + ih_context_builder_sources).
_MOCK_MODE = os.getenv("MOCK_CONFIG", "false").lower().strip() == "true"

# Tenant whose Context Builder config is loaded in DB mode. The historical
# config was global; this preserves that behaviour by defaulting to a single
# tenant while allowing per-tenant configs to be selected explicitly.
_DEFAULT_TENANT_ID = os.getenv(
    "CONTEXT_BUILDER_TENANT_ID", os.getenv("DEFAULT_TENANT_ID", "ihtenant1")
)


def _interpolate_env_vars(raw: str) -> str:
    """Replace ``${VAR_NAME}`` placeholders with environment variable values.

    When a referenced variable is **not** set in the process environment the
    placeholder is left untouched (preserving the historical fail-loud
    contract), but a single ``WARNING`` is emitted listing every unresolved
    variable.  Without this hint, the downstream pydantic error surfaces as
    a cryptic type-mismatch (e.g. ``unable to parse string as an integer,
    input_value='${ASK_MODE_MIN_SIMILARITY}'``) and gives the operator no
    clue which variable to define.
    """

    _unresolved: set[str] = set()

    def _replacer(match: re.Match) -> str:
        var = match.group(1)
        value = os.getenv(var)
        if value is None:
            _unresolved.add(var)
            return match.group(0)
        return value

    interpolated = _ENV_VAR_PATTERN.sub(_replacer, raw)

    if _unresolved:
        logger.warning(
            "[CONTEXT_BUILDER] %d environment variable placeholder(s) "
            "could not be resolved while loading the config: %s. "
            "Set them in .env (see .env.example for defaults) or the JSON "
            "schema validation step that runs next will fail with a "
            "confusing type error.",
            len(_unresolved),
            sorted(_unresolved),
        )

    return interpolated


def load_context_builder_config(
    tenant_id: str | None = None,
) -> ContextBuilderConfig:
    """Load and validate the Context Builder configuration.

    Two backing stores are supported, selected by the ``MOCK_CONFIG`` env var:

      * ``MOCK_CONFIG=true``  — read from the local JSON file
        (``config/context_builder_config.json``). Used for local/dev.
      * ``MOCK_CONFIG=false`` — read from Postgres/RDS
        (``ih_context_builder_configs`` + ``ih_context_builder_sources``),
        scoped to *tenant_id* (defaults to ``CONTEXT_BUILDER_TENANT_ID``).

    In both cases ``${VAR}`` placeholders in string values are interpolated
    from the environment before pydantic validation.
    """
    if _MOCK_MODE:
        return _load_config_from_file()
    return _load_config_from_db(tenant_id or _DEFAULT_TENANT_ID)


def _load_config_from_file() -> ContextBuilderConfig:
    """Load the Context Builder config from the local JSON file (mock mode).

    Resolution order:
      1. ``CONTEXT_BUILDER_CONFIG_PATH`` env var (absolute or relative to cwd).
      2. ``config/context_builder_config.json`` relative to the project root.
    """
    config_path = os.getenv("CONTEXT_BUILDER_CONFIG_PATH", "")
    if not config_path:
        project_root = Path(__file__).resolve().parents[3]
        config_path = str(project_root / "config" / "context_builder_config.json")

    path = Path(config_path)
    if not path.exists():
        logger.warning(
            "[CONTEXT_BUILDER] Config file not found at %s — using defaults", path
        )
        return ContextBuilderConfig()

    raw_text = path.read_text(encoding="utf-8")
    interpolated = _interpolate_env_vars(raw_text)

    try:
        data = json.loads(interpolated)
    except json.JSONDecodeError as exc:
        logger.error(
            "[CONTEXT_BUILDER] Invalid JSON in %s: %s — using defaults", path, exc
        )
        return ContextBuilderConfig()

    config = ContextBuilderConfig(**data)
    logger.info(
        "[CONTEXT_BUILDER] Config loaded from file — enabled=%s, strategy=%s, sources=%d",
        config.enabled,
        config.retrieval_strategy.value,
        len(config.context_sources),
    )
    return config


def _load_config_from_db(tenant_id: str) -> ContextBuilderConfig:
    """Assemble the Context Builder config from the RDS/Postgres tables.

    Reads the single settings row for *tenant_id* plus its ordered source rows
    and reassembles the same structure the JSON file produces, then runs the
    shared ``${VAR}`` interpolation before pydantic validation. Falls back to
    ``ContextBuilderConfig()`` defaults if the tenant has no settings row or a
    database error occurs.
    """
    # Lazy import keeps mock mode free of any DB dependency.
    from tenantconfig.database import (
        ContextBuilderConfigTable,
        ContextBuilderSourceTable,
        SessionLocal,
    )

    session = SessionLocal()
    try:
        settings = (
            session.query(ContextBuilderConfigTable)
            .filter(ContextBuilderConfigTable.tenant_id == tenant_id)
            .one_or_none()
        )
        if settings is None:
            logger.warning(
                "[CONTEXT_BUILDER] No config row for tenant_id=%s — using defaults",
                tenant_id,
            )
            return ContextBuilderConfig()

        source_rows = (
            session.query(ContextBuilderSourceTable)
            .filter(ContextBuilderSourceTable.tenant_id == tenant_id)
            .order_by(ContextBuilderSourceTable.priority.asc())
            .all()
        )

        context_sources: list[dict] = []
        for row in source_rows:
            source: dict = {
                "name": row.name,
                "enabled": row.enabled,
                "ask_mode": row.ask_mode,
                "priority": row.priority,
                "requires_synthesis": row.requires_synthesis,
                "enterprise_memory": row.enterprise_memory or {},
            }
            if row.event_source is not None:
                source["event_source"] = row.event_source
            if row.applicable_phases:
                source["applicable_phases"] = list(row.applicable_phases)
            context_sources.append(source)

        data: dict = {
            "enabled": settings.enabled,
            "retrieval_strategy": settings.retrieval_strategy,
            "max_context_chars": settings.max_context_chars,
            "fallback_to_llm_only": settings.fallback_to_llm_only,
            "context_sources": context_sources,
        }
        if settings.retrieval_triggers is not None:
            data["retrieval_triggers"] = settings.retrieval_triggers
        if settings.project_context is not None:
            data["project_context"] = settings.project_context
        if settings.chat_context is not None:
            data["chat_context"] = settings.chat_context
    except Exception as exc:  # noqa: BLE001 — fail soft to defaults
        logger.error(
            "[CONTEXT_BUILDER] Failed to load config from DB for tenant_id=%s: %s "
            "— using defaults",
            tenant_id,
            exc,
        )
        return ContextBuilderConfig()
    finally:
        session.close()

    # Reuse the JSON-text interpolation so ${VAR} placeholders stored in the
    # DB (e.g. base_url, similarity_percentage) resolve identically to the file.
    interpolated = _interpolate_env_vars(json.dumps(data))
    data = json.loads(interpolated)

    config = ContextBuilderConfig(**data)
    logger.info(
        "[CONTEXT_BUILDER] Config loaded from DB (tenant_id=%s) — enabled=%s, "
        "strategy=%s, sources=%d",
        tenant_id,
        config.enabled,
        config.retrieval_strategy.value,
        len(config.context_sources),
    )
    return config



# ---------------------------------------------------------------------------
# Journey phase detection
# ---------------------------------------------------------------------------


def _has_execution_payload_in_messages(messages) -> bool:
    """Return True when any assistant message embeds an EXECUTION_PAYLOAD block.

    Used to detect journeys created via external API (create_journey) where a
    plan has been generated and shown in the conversation but was never formally
    attached to Temporal state via attach_plan(), leaving wf.plan=None even
    though a real plan exists in the conversation context.
    """
    for msg in (messages or []):
        if getattr(msg, "role", None) != "assistant":
            continue
        content = getattr(msg, "content", None) or ""
        if isinstance(content, list):
            content = " ".join(
                block.get("text", "")
                for block in content
                if isinstance(block, dict)
            )
        if "<!-- EXECUTION_PAYLOAD" in content:
            return True
    return False


def detect_journey_phase(
    *,
    is_first_turn: bool,
    replan_mode: bool,
    workflow: Optional[Workflow] = None,
    messages: list[ChatMessage] | None = None,
) -> JourneyPhase:
    """Determine the current journey phase from pre-LLM-call signals.

    The phase dictates whether the Context Builder fires and which
    Enterprise Memory sources are queried.

    Decision tree (evaluated top-to-bottom, first match wins):
      1. ``replan_mode`` is True → REPLAN
      2. Most recent journey-builder assistant message (skipping any ask-mode
         replies) contains a context-gathering form → CONTEXT_GATHERING
      3. No plan exists yet (workflow is None or has no plan) → INDICATIVE_JOURNEY
         (covers both the first turn and a follow-up after a greeting-only turn)
      4. Workflow has a plan → REFINED_JOURNEY
      5. Otherwise → CONTEXT_GATHERING
    """
    logger.info(
        "[PHASE_DETECT] Inputs — is_first_turn=%s, replan_mode=%s, "
        "workflow_id=%s, workflow_state=%s, workflow_has_plan=%s, msg_count=%d",
        is_first_turn,
        replan_mode,
        getattr(workflow, "id", None),
        getattr(workflow, "state", None),
        workflow.plan is not None if workflow else False,
        len(messages) if messages else 0,
    )

    if replan_mode:
        logger.info("[PHASE_DETECT] → REPLAN (replan_mode=True)")
        return JourneyPhase.REPLAN

    # Check if the assistant's last reply contains a context-gathering form.
    # This MUST be evaluated BEFORE the plan-existence check because the
    # persisted Workflow.plan remains None during context-gathering turns
    # (the indicative EXECUTION_PAYLOAD is streamed to the frontend but
    # never stored in Workflow.plan until refinement/approval).  Without
    # this ordering, every context-gathering turn would be misclassified
    # as INDICATIVE_JOURNEY, triggering redundant Method One retrieval.
    #
    # The user can switch to ask-mode at any point during a journey and
    # have multiple ask-mode exchanges.  When they switch back, the last
    # N assistant messages may all be ask-mode replies (no json blocks).
    # We scan backward through assistant messages, skipping ask-mode
    # responses (identified by having zero ```json blocks), until we find
    # the most recent journey-builder response.  If THAT response has a
    # context form, the journey is still in context-gathering phase.
    if messages:
        _last_journey_builder_msg = _get_last_journey_builder_assistant(messages)
        if _last_journey_builder_msg and _has_context_gathering_form(
            _last_journey_builder_msg
        ):
            logger.info(
                "[PHASE_DETECT] → CONTEXT_GATHERING "
                "(latest journey-builder assistant has context form)"
            )
            return JourneyPhase.CONTEXT_GATHERING

    # No plan produced yet → still in the indicative-journey phase.
    # This covers: (a) actual first turn, (b) follow-up after a greeting-only
    # turn where no plan was generated.
    # Exception: APPROVED / PLAN_READY workflows already have a plan even if
    # workflow.plan is None (the Temporal query doesn't return the plan body).
    # Treat these as REFINED_JOURNEY to avoid redundant Method One retrieval.
    if workflow is None or workflow.plan is None:
        if workflow is not None and workflow.state in (
            WorkflowState.APPROVED,
            WorkflowState.PLAN_READY,
        ):
            logger.info(
                "[PHASE_DETECT] → REFINED_JOURNEY (workflow=%s, state=%s — "
                "plan already exists even though plan field is None)",
                workflow.id,
                workflow.state.value,
            )
            return JourneyPhase.REFINED_JOURNEY
        # Journey created via external create_journey API: the plan was generated
        # and shown in the conversation (EXECUTION_PAYLOAD comment present) but
        # attach_plan() was never called so wf.plan is still None in Temporal.
        # Treat as REFINED_JOURNEY to avoid triggering Method One retrieval and
        # to allow the LLM to modify the existing plan correctly.
        if messages and _has_execution_payload_in_messages(messages):
            logger.info(
                "[PHASE_DETECT] → REFINED_JOURNEY (workflow=%s — EXECUTION_PAYLOAD "
                "found in conversation messages; plan shown but wf.plan is None in "
                "Temporal state, likely created via external API)",
                "None" if workflow is None else workflow.id,
            )
            return JourneyPhase.REFINED_JOURNEY
        logger.info(
            "[PHASE_DETECT] → INDICATIVE_JOURNEY (workflow=%s, plan=%s)",
            "None" if workflow is None else workflow.id,
            "None" if workflow is None else ("exists" if workflow.plan else "None"),
        )
        return JourneyPhase.INDICATIVE_JOURNEY

    # If workflow has a plan, we're refining it
    if workflow is not None and workflow.plan is not None:
        logger.info(
            "[PHASE_DETECT] → REFINED_JOURNEY (workflow=%s has plan)",
            workflow.id,
        )
        return JourneyPhase.REFINED_JOURNEY

    # Fallback
    logger.info("[PHASE_DETECT] → CONTEXT_GATHERING (fallback)")
    return JourneyPhase.CONTEXT_GATHERING


def _get_last_journey_builder_assistant(messages: list[ChatMessage]) -> str | None:
    """Return the content of the most recent journey-builder assistant message.

    Journey-builder responses always contain ```json code blocks (plan steps
    or context-gathering forms).  Ask-mode responses never do.  This function
    scans backward through assistant messages, skipping any that lack json
    blocks (ask-mode replies), and returns the first one that has json blocks.

    This allows the phase detector to "see through" any number of interleaved
    ask-mode exchanges to find the actual journey state.
    """
    for msg in reversed(messages):
        if msg.role != "assistant" or not msg.content:
            continue
        content = (
            msg.content
            if isinstance(msg.content, str)
            else " ".join(
                block.get("text", "")
                for block in msg.content
                if isinstance(block, dict)
            )
        )
        # Journey-builder messages always have ```json blocks
        if re.search(r"```\s*json", content, re.IGNORECASE):
            return content
        # Legacy XML-based context forms (no json block but has <metadata>)
        if "<metadata>" in content and "CONTEXT_GATHERING" in content:
            return content
    return None


def _has_context_gathering_form(content: str) -> bool:
    """Lightweight check for a context-gathering form in assistant output.

    Looks for the JSON question/options pattern emitted by ``journey_builder.md``
    during context-gathering turns, or legacy ``<metadata>`` XML blocks.
    """
    for raw in re.findall(r"```\s*json\s*\n?([\s\S]*?)```", content, re.IGNORECASE):
        raw = raw.strip()
        try:
            parsed = json.loads(raw)
        except Exception:
            continue
        if (
            isinstance(parsed, dict)
            and "question" in parsed
            and "metadata" not in parsed
        ):
            return True

    if "<metadata>" in content and "CONTEXT_GATHERING" in content:
        return True

    return False


# ---------------------------------------------------------------------------
# Context Builder Service
# ---------------------------------------------------------------------------


class ContextBuilderService:
    """Retrieves journey context from Enterprise Memory collections.

    Lifecycle:
      1. ``should_retrieve(phase)`` — check if retrieval is warranted.
      2. ``build_context(...)``     — summarise query → retrieve → merge → format.
    """

    def __init__(self, config: ContextBuilderConfig | None = None, tenant_id: str | None = None):
        self._tenant_id = tenant_id
        self._config = config or load_context_builder_config(tenant_id)
        # Cache for project document context keyed by frozenset of ingestion IDs.
        # Once retrieved, project documents don't change mid-conversation, so we
        # avoid redundant EM API calls on subsequent turns.
        # Bounded to 128 entries — oldest evicted on overflow.
        self._project_doc_cache: OrderedDict[frozenset[str], str] = OrderedDict()
        self._project_doc_cache_max = 128
        # Shared aiohttp session reused across synthesis LLM calls (avoids
        # per-call TCP handshake overhead).
        self._aiohttp_session: aiohttp.ClientSession | None = None
        # Genwiz token cache: maps auth_token_url -> (token, expires_at_epoch).
        # Tokens are re-fetched automatically when expired (60s safety buffer).
        self._genwiz_token_cache: dict[str, tuple[str, float]] = {}
        self._genwiz_token_lock = asyncio.Lock()

    async def _get_aiohttp_session(self) -> aiohttp.ClientSession:
        """Return the shared aiohttp session, creating it lazily if needed."""
        if self._aiohttp_session is None or self._aiohttp_session.closed:
            timeout = aiohttp.ClientTimeout(total=60)
            self._aiohttp_session = aiohttp.ClientSession(timeout=timeout)
        return self._aiohttp_session

    @property
    def config(self) -> ContextBuilderConfig:
        return self._config

    def reload_config(self) -> None:
        """Hot-reload configuration from the active backing store."""
        self._config = load_context_builder_config(self._tenant_id)

    # -- gate ----------------------------------------------------------------

    def should_retrieve(self, phase: JourneyPhase) -> bool:
        """Return True if retrieval is enabled globally AND for this phase."""
        if not self._config.enabled:
            logger.info(
                "[CONTEXT_BUILDER] should_retrieve=False — config.enabled=False"
            )
            return False
        _env_enabled = os.getenv("CONTEXT_BUILDER_ENABLED", "true").lower() == "true"
        if not _env_enabled:
            logger.info(
                "[CONTEXT_BUILDER] should_retrieve=False — CONTEXT_BUILDER_ENABLED env=false"
            )
            return False
        _phase_active = self._config.retrieval_triggers.is_active(phase)
        logger.info(
            "[CONTEXT_BUILDER] should_retrieve=%s — phase=%s, "
            "triggers={indicative=%s, context_gathering=%s, refined=%s, replan=%s}",
            _phase_active,
            phase.value,
            self._config.retrieval_triggers.indicative_journey,
            self._config.retrieval_triggers.context_gathering,
            self._config.retrieval_triggers.refined_journey,
            self._config.retrieval_triggers.replan,
        )
        return _phase_active

    # -- main entry ----------------------------------------------------------

    async def build_context(
        self,
        *,
        messages: list[ChatMessage],
        phase: JourneyPhase,
        subject_token: str | None = None,
        tenant_config: Optional[TenantConfig] = None,
        transaction_id: str | None = None,
        product_caller: str | None = None,
        conversation_summary: str | None = None,
    ) -> str:
        """Retrieve and format journey context from Enterprise Memory.

        Returns a formatted string ready for injection into the LLM system
        prompt, or an empty string if nothing was retrieved.
        """
        result = await self.build_context_with_metadata(
            messages=messages,
            phase=phase,
            subject_token=subject_token,
            tenant_config=tenant_config,
            transaction_id=transaction_id,
            product_caller=product_caller,
            conversation_summary=conversation_summary,
        )
        return result.formatted_context

    async def build_context_with_metadata(
        self,
        *,
        messages: list[ChatMessage],
        phase: JourneyPhase,
        subject_token: str | None = None,
        tenant_config: Optional[TenantConfig] = None,
        transaction_id: str | None = None,
        product_caller: str | None = None,
        trace_id: str | None = None,
        conversation_summary: str | None = None,
    ) -> ContextBuildResult:
        """Retrieve and format journey context from Enterprise Memory with metadata.

        Returns a ContextBuildResult containing the formatted context string and
        metadata about whether sa_plan was found (for journey_source event emission).
        """
        sources = self._config.sources_for_phase(phase)
        if not sources:
            logger.info(
                "[CONTEXT_BUILDER] No sources configured for phase=%s", phase.value
            )
            return ContextBuildResult()

        # Resolve queries — Method1 sources need a client-name-free generic query
        # because they contain general templates, not client-specific content.
        _has_method1_sources = any(
            getattr(s.enterprise_memory, "method_one_retrieval", False)
            for s in sources
            if s.enterprise_memory
        )
        if _has_method1_sources:
            # Both queries are independent — run them concurrently.
            _queries = await asyncio.gather(
                self._resolve_search_query(messages, tenant_config, conversation_summary=conversation_summary),
                self._resolve_search_query(messages, tenant_config, for_method1=True, conversation_summary=conversation_summary),
            )
            search_query, method1_query = _queries
            if not method1_query:
                method1_query = search_query
        else:
            search_query = await self._resolve_search_query(messages, tenant_config, conversation_summary=conversation_summary)
            method1_query = search_query

        if not search_query:
            logger.warning("[CONTEXT_BUILDER] Empty search query — skipping retrieval")
            return ContextBuildResult()

        logger.info(
            "[CONTEXT_BUILDER] phase=%s, strategy=%s, sources=%s, query=%s",
            phase.value,
            self._config.retrieval_strategy.value,
            [s.name for s in sources],
            search_query[:120],
        )
        if _has_method1_sources and method1_query != search_query:
            logger.info(
                "[CONTEXT_BUILDER] Method1 generic query: %s", method1_query[:120]
            )

        em_token = self._exchange_token(subject_token, sources)

        # Split Method1 and non-Method1 sources so each gets the right query
        method1_sources = (
            [
                s
                for s in sources
                if getattr(s.enterprise_memory, "method_one_retrieval", False)
            ]
            if _has_method1_sources
            else []
        )
        other_sources = (
            [
                s
                for s in sources
                if not getattr(s.enterprise_memory, "method_one_retrieval", False)
            ]
            if _has_method1_sources
            else sources
        )

        strategy = self._config.retrieval_strategy
        results: list = []

        # Retrieve from non-Method1 sources with the full (client-aware) query
        if other_sources:
            if strategy == RetrievalStrategy.UNION:
                results += await self._retrieve_union(
                    other_sources,
                    search_query,
                    em_token,
                    transaction_id,
                    product_caller,
                    trace_id=trace_id,
                )
            elif strategy == RetrievalStrategy.SEQUENTIAL_FALLBACK:
                results += await self._retrieve_sequential(
                    other_sources,
                    search_query,
                    em_token,
                    transaction_id,
                    product_caller,
                    trace_id=trace_id,
                )
            else:
                results += await self._retrieve_priority(
                    other_sources,
                    search_query,
                    em_token,
                    transaction_id,
                    product_caller,
                    trace_id=trace_id,
                )

        # Retrieve from Method1 sources with the generic (client-free) query
        if method1_sources:
            if strategy == RetrievalStrategy.UNION:
                results += await self._retrieve_union(
                    method1_sources,
                    method1_query,
                    em_token,
                    transaction_id,
                    product_caller,
                    trace_id=trace_id,
                )
            elif strategy == RetrievalStrategy.SEQUENTIAL_FALLBACK:
                results += await self._retrieve_sequential(
                    method1_sources,
                    method1_query,
                    em_token,
                    transaction_id,
                    product_caller,
                    trace_id=trace_id,
                )
            else:
                results += await self._retrieve_priority(
                    method1_sources,
                    method1_query,
                    em_token,
                    transaction_id,
                    product_caller,
                    trace_id=trace_id,
                )

        if not results:
            logger.info("[CONTEXT_BUILDER] No context retrieved from any source")
            return ContextBuildResult()

        formatted, _condensed = await self._format_context(
            results, tenant_config, phase=phase, messages=messages
        )
        logger.info(
            "[CONTEXT_BUILDER] Context ready — %d source(s), %d chars",
            len(results),
            len(formatted),
        )

        # Extract Method One metadata from the first result that has sa_plan
        has_sa_plan = False
        selected_sa = None
        sa_plan = []
        method_one_retrieval = False
        source_name = None

        for result in results:
            if result.method_one_retrieval:
                method_one_retrieval = True
                source_name = result.source_name
                if result.sa_plan:
                    has_sa_plan = True
                    selected_sa = result.selected_sa
                    sa_plan = result.sa_plan
                    break

        return ContextBuildResult(
            formatted_context=formatted,
            has_sa_plan=has_sa_plan,
            selected_sa=selected_sa,
            sa_plan=sa_plan,
            condensed_sa_plan=_condensed,
            method_one_retrieval=method_one_retrieval,
            source_name=source_name,
        )

    # -- ask mode entry ------------------------------------------------------

    async def build_ask_mode_context(
        self,
        *,
        messages: list[ChatMessage],
        subject_token: str | None = None,
        transaction_id: str | None = None,
        product_caller: str | None = None,
        tenant_config: Optional["TenantConfig"] = None,
        exclude_sources: list[str] | None = None,
        trace_id: str | None = None,
        conversation_summary: str | None = None,
    ) -> AskModeResult:
        """Retrieve context from ask-mode sources for simple Q&A.

        Uses the same retrieval strategy as journey context but queries only
        sources flagged with ``askMode: true`` in the config.  Multiple
        sources are supported and resolved by priority, just like journey
        planning sources.

        Returns an ``AskModeResult`` containing the formatted context string,
        confidence scores (avg/max similarity), and chunk counts so the
        caller can decide whether the retrieved context is trustworthy.
        """
        if not self._config.enabled:
            return AskModeResult()

        sources = self._config.ask_mode_sources()
        if exclude_sources:
            sources = [s for s in sources if s.name not in exclude_sources]
            logger.info(
                "[ASK_MODE] Excluded sources %s — remaining: %s",
                exclude_sources,
                [s.name for s in sources],
            )
        if not sources:
            logger.info("[ASK_MODE] No ask-mode sources configured")
            return AskModeResult()

        # ── LLM-based intent detection + query generation ─────────────────
        # Instead of fragile regex heuristics, collect the recent conversation
        # (user + assistant turns) and let the summarization LLM decide:
        #   - Whether this message needs enterprise memory retrieval at all
        #   - If yes, what the optimal search query should be
        # The LLM returns "NO_SEARCH" for greetings/fillers, or a search query.

        _conv_turns: list = []
        for msg in messages:
            if msg.content:
                _text = (
                    msg.content
                    if isinstance(msg.content, str)
                    else " ".join(
                        b.get("text", "") for b in msg.content if isinstance(b, dict)
                    )
                ).strip()
                # Skip injected context blocks
                if _text and "ASK MODE CONTEXT" not in _text and len(_text) < 2000:
                    from models.chat_completion import ChatMessage as _ChatMessage

                    _conv_turns.append(_ChatMessage(role=msg.role, content=_text))

        if not _conv_turns:
            logger.warning("[ASK_MODE] No conversation turns — skipping retrieval")
            return AskModeResult()

        # Use LLM to generate search query (or NO_SEARCH for greetings/fillers)
        search_query = ""
        if tenant_config is not None:
            from services.document_retrieval_service import DocumentRetrievalService

            _doc_svc = DocumentRetrievalService(tenant_config=tenant_config)
            search_query = await _doc_svc.resolve_ask_mode_query(
                _conv_turns, tenant_config,
                conversation_summary=conversation_summary,
            )
            search_query = (search_query or "").strip()

        # If LLM says NO_SEARCH, this is a greeting/filler — skip retrieval
        if search_query.upper() == "NO_SEARCH" or not search_query:
            _last_user = ""
            for msg in reversed(messages):
                if msg.role == "user" and msg.content:
                    _last_user = (
                        msg.content if isinstance(msg.content, str) else ""
                    ).strip()[:60]
                    break
            if search_query.upper() == "NO_SEARCH":
                logger.info(
                    "[ASK_MODE] LLM determined no retrieval needed for '%s'",
                    _last_user,
                )
            else:
                logger.warning(
                    "[ASK_MODE] LLM returned empty query for '%s' — skipping retrieval",
                    _last_user,
                )
            return AskModeResult()

        search_query = search_query[:1000]
        logger.info(
            "[ASK_MODE] LLM-generated search query: %s",
            search_query[:120],
        )

        logger.info(
            "[ASK_MODE] strategy=%s, sources=%s, query=%s",
            self._config.retrieval_strategy.value,
            [s.name for s in sources],
            search_query[:120],
        )

        em_token = self._exchange_token(subject_token, sources)

        strategy = self._config.retrieval_strategy
        if strategy == RetrievalStrategy.UNION:
            results = await self._retrieve_union(
                sources, search_query, em_token, transaction_id, product_caller, trace_id=trace_id
            )
        elif strategy == RetrievalStrategy.SEQUENTIAL_FALLBACK:
            results = await self._retrieve_sequential(
                sources, search_query, em_token, transaction_id, product_caller, trace_id=trace_id
            )
        else:
            # Ask-mode priority with knowledge-gap fallback:
            # Try sources in priority order. If a Method1 source returns chunks
            # but no llm_response (knowledge gap), skip it and try the next source.
            results = await self._retrieve_ask_mode_priority(
                sources, search_query, em_token, transaction_id, product_caller, trace_id=trace_id
            )

        if not results:
            logger.info("[ASK_MODE] No context retrieved from any source")
            return AskModeResult(search_attempted=True)

        # For sources with llm_response: check if it indicates a knowledge gap.
        # A response that says "insufficient information" means the source
        # could not produce a useful answer — filter it out so the caller
        # can offer the AI-generated answer option.
        _useful_results: list[RetrievedContext] = []
        for _r in results:
            if _r.llm_response and self._is_knowledge_gap_response(_r.llm_response):
                logger.info(
                    "[ASK_MODE] source '%s' returned a knowledge-gap response "
                    "— treating as no answer",
                    _r.source_name,
                )
            else:
                _useful_results.append(_r)

        if not _useful_results:
            logger.info(
                "[ASK_MODE] All sources returned knowledge-gap responses — no useful context"
            )
            return AskModeResult(search_attempted=True)

        results = _useful_results

        # Collect similarity scores and build context
        all_similarities: list[float] = []
        total_chunks = 0
        source_names: list[str] = []
        all_raw_entities: list[dict] = []

        parts: list[str] = ["[ASK MODE CONTEXT START]"]
        char_budget = self._config.max_context_chars
        chars_used = 0

        for result in results:
            if chars_used >= char_budget:
                break

            source_names.append(result.source_name)
            source_header = (
                f"\n--- Source: {result.source_name} "
                f"(collection: {result.classification_context}) ---"
            )
            parts.append(source_header)
            chars_used += len(source_header)

            # --- Method1: use the synthesized LLM response as primary context ---
            if result.method_one_retrieval and result.llm_response:
                # Synthesized answer — treat as 100% confidence (method1 already
                # scored and ranked the relevant content before synthesizing).
                all_similarities.append(100.0)
                trimmed = result.llm_response.strip()[: char_budget - chars_used]
                if trimmed:
                    parts.append(trimmed)
                    chars_used += len(trimmed)
                total_chunks += len(result.chunks)
                if result.entities:
                    all_raw_entities.extend(result.entities)

            # --- Non-method1 with llm_response: primary answer + all chunks ---
            elif result.llm_response:
                # Use EM-synthesized llm_response as primary context
                parts.append("[Synthesized Answer]")
                chars_used += len("[Synthesized Answer]")
                trimmed = result.llm_response.strip()[: char_budget - chars_used]
                if trimmed:
                    parts.append(trimmed)
                    chars_used += len(trimmed)

                # Append ALL returned chunks as supporting evidence
                if result.chunks and chars_used < char_budget:
                    parts.append("\n[Supporting Evidence]")
                    chars_used += len("\n[Supporting Evidence]")
                    for chunk in result.chunks:
                        if chars_used >= char_budget:
                            break
                        total_chunks += 1

                        sim = chunk.get("similarity_percentage") or chunk.get(
                            "cosine_similarity"
                        )
                        if sim is not None:
                            try:
                                sim_val = float(sim)
                                if sim_val <= 1.0:
                                    sim_val *= 100
                                all_similarities.append(sim_val)
                            except (ValueError, TypeError):
                                pass

                        text = (
                            chunk.get("chunk_text")
                            or chunk.get("text")
                            or chunk.get("content")
                            or ""
                        )
                        if text:
                            trimmed = text.strip()[: char_budget - chars_used]
                            parts.append(trimmed)
                            chars_used += len(trimmed)

                if result.entities:
                    all_raw_entities.extend(result.entities)

            # --- Primary: use companion_summary from ARC entities ---
            elif result.entities:
                all_raw_entities.extend(result.entities)
                for entity in result.entities:
                    if chars_used >= char_budget:
                        break

                    # Similarity from entity confidence (0-100 scale)
                    confidence = entity.get("confidence")
                    if confidence is not None:
                        try:
                            all_similarities.append(float(confidence))
                        except (ValueError, TypeError):
                            pass

                    summary = entity.get("companion_summary", "")
                    if summary:
                        trimmed = summary.strip()[: char_budget - chars_used]
                        parts.append(trimmed)
                        chars_used += len(trimmed)

                # Chunk count still reflects underlying retrieval
                total_chunks += len(result.chunks)

            else:
                # --- Fallback: raw chunks when no ARC entities present ---
                for chunk in result.chunks:
                    if chars_used >= char_budget:
                        break
                    total_chunks += 1

                    sim = chunk.get("similarity_percentage") or chunk.get(
                        "cosine_similarity"
                    )
                    if sim is not None:
                        try:
                            sim_val = float(sim)
                            if sim_val <= 1.0:
                                sim_val *= 100
                            all_similarities.append(sim_val)
                        except (ValueError, TypeError):
                            pass

                    text = (
                        chunk.get("chunk_text")
                        or chunk.get("text")
                        or chunk.get("content")
                        or ""
                    )
                    if text:
                        trimmed = text.strip()[: char_budget - chars_used]
                        parts.append(trimmed)
                        chars_used += len(trimmed)

            parts.append(f"--- End Source: {result.source_name} ---")

        parts.append("[ASK MODE CONTEXT END]")
        formatted = "\n\n".join(parts)

        avg_sim = (
            sum(all_similarities) / len(all_similarities) if all_similarities else 0.0
        )
        max_sim = max(all_similarities) if all_similarities else 0.0

        # Normalize raw entities into typed components for Canvas
        normalized_entities = self._normalize_entities(all_raw_entities)

        # Resolve per-source skill: use the skill from the highest-priority
        # source that actually contributed context to this result.
        _resolved_skill: str | None = None
        _source_skill_map = {s.name: s.skill for s in sources if s.skill}
        for _sn in source_names:
            if _sn in _source_skill_map:
                _resolved_skill = _source_skill_map[_sn]
                break

        _resolved_event_source: str | None = None
        _source_event_map = {s.name: s.event_source for s in sources if s.event_source}
        for _sn in source_names:
            if _sn in _source_event_map:
                _resolved_event_source = _source_event_map[_sn]
                break

        logger.info(
            "[ASK_MODE] Context ready — %d source(s), %d chunks, %d entities, "
            "%d chars, avg_similarity=%.1f%%, max_similarity=%.1f%%",
            len(results),
            total_chunks,
            len(all_raw_entities),
            len(formatted),
            avg_sim,
            max_sim,
        )
        return AskModeResult(
            formatted_context=formatted,
            has_context=True,
            search_attempted=True,
            avg_similarity=avg_sim,
            max_similarity=max_sim,
            total_chunks=total_chunks,
            source_names=source_names,
            entities=normalized_entities,
            resolved_skill=_resolved_skill,
            resolved_event_source=_resolved_event_source,
        )

    # -- conversational message detection ------------------------------------

    # Regex patterns for messages that should NOT trigger EM retrieval.
    # Covers greetings, confirmations, rejections, thanks, and short
    # conversational filler.  Anchored to full message (^...$) so partial
    # matches inside real questions don't fire.
    # Compiled once — matches greetings, confirmations, rejections, and filler
    # phrases that should never trigger an Enterprise Memory search.
    # Longer alternatives are listed BEFORE shorter ones to avoid the regex
    # engine stopping at a partial match (e.g. "thank" in "thank you").
    _CONVERSATIONAL_RE = re.compile(
        r"^("
        # Greetings
        r"h(i|ey|ello|owdy|iya)(\s+there)?[!.\s]*"
        r"|good\s*(morning|afternoon|evening|day)[!.\s]*"
        r"|what'?s\s+up[!?\s]*"
        r"|yo[!.\s]*"
        # Confirmations
        r"|y(es|ep|eah|up|a)[!.\s]*"
        r"|sure[!.\s]*"
        r"|ok(ay)?[!.\s]*"
        r"|go\s+ahead[!.\s]*"
        r"|proceed[!.\s]*"
        r"|let'?s\s+(do\s+it|go|proceed)[!.\s]*"
        r"|sounds?\s+good[!.\s]*"
        r"|(that\s+)?sounds?\s+(good|great|fine)[!.\s]*"
        r"|that'?s?\s+(fine|great|good|correct|right)[!.\s]*"
        r"|please\s+proceed[!.\s]*"
        r"|yes[,\s]*(please|proceed|go\s+ahead|do\s+it)[!.\s]*"
        r"|yes[,\s]*proceed\s+with\s+.{0,60}[!.\s]*"
        # Rejections — explicit "no, thank you" listed first (longer match wins)
        r"|no[,.\s]+thank\s+you[!.\s]*"
        r"|no[!.\s]*"
        r"|nope[!.\s]*"
        r"|not?\s+(now|yet|right\s+now|at\s+this\s+time)[!.\s]*"
        r"|i'?m\s+(good|fine|ok(ay)?)[!.\s]*"
        r"|never\s*mind[!.\s]*"
        r"|cancel[!.\s]*"
        # Thanks / closers — longer alternatives first
        r"|thank\s+you(\s+so\s+much)?[!.\s]*"
        r"|thanks?[!.\s]*"
        r"|cheers[!.\s]*"
        r"|bye[!.\s]*"
        r"|goodbye[!.\s]*"
        r"|see\s+you[!.\s]*"
        r"|great[!.\s]*"
        r"|awesome[!.\s]*"
        r"|perfect[!.\s]*"
        r"|cool[!.\s]*"
        r"|got\s+it[!.\s]*"
        r"|understood[!.\s]*"
        r"|done[!.\s]*"
        r"|noted[!.\s]*"
        r"|alright[!.\s]*"
        r")$",
        re.IGNORECASE,
    )

    # Interrogative words that signal a real question even when the message is short.
    _INTERROGATIVE_RE = re.compile(
        r"\b(what|which|where|when|why|how|who|whose|whom)\b", re.IGNORECASE
    )

    @classmethod
    def is_conversational_message(cls, text: str) -> bool:
        """Return True if *text* is a greeting, confirmation, or short filler.

        These messages should NOT be sent to Enterprise Memory for retrieval;
        the LLM handles them with the skill instructions alone.

        Uses an exhaustive regex pattern list.  Short phrases like
        "client success stories" are NOT treated as conversational even though
        they are ≤3 words — only known filler patterns are matched.
        """
        normalized = text.strip()
        return bool(cls._CONVERSATIONAL_RE.match(normalized))

    # -- ARC entity normalisation --------------------------------------------

    @classmethod
    def _normalize_entity_components(cls, entity: dict) -> list[dict]:
        """Flatten companion_data into a typed components list for Canvas.

        Canvas switches on ``component["type"]`` to decide how to render:
          - ``"link"``         → anchor / button  (sub-field: link_type)
          - ``"contact"``      → contact tile     (sub-field: role)
          - ``"client_story"`` → story card
          - ``"description"``  → text block

        Returns an empty list when companion_data is absent.
        """
        cd = entity.get("companion_data") or {}
        components: list[dict] = []

        # --- links from catalog_links ---
        # Handles both list-of-objects keys (e.g. direct_links, demo_videos)
        # and scalar string keys (e.g. microsite, product_roadmap, additional_docs).
        # Any new link type added by ARC is picked up automatically.
        def _append_catalog_links(catalog: dict, asset_name: str = "") -> None:
            for link_type, value in catalog.items():
                if isinstance(value, list):
                    for item in value:
                        if isinstance(item, dict):
                            url = item.get("url", "")
                            label = (
                                item.get("label") or link_type.replace("_", " ").title()
                            )
                            if url:
                                ltype = (
                                    "direct"
                                    if link_type == "direct_links"
                                    else link_type
                                )
                                comp: dict = {
                                    "type": "link",
                                    "label": label,
                                    "url": url,
                                    "link_type": ltype,
                                }
                                if asset_name:
                                    comp["asset"] = asset_name
                                components.append(comp)
                elif isinstance(value, str) and value:
                    label = link_type.replace("_", " ").title()
                    comp = {
                        "type": "link",
                        "label": label,
                        "url": value,
                        "link_type": link_type,
                    }
                    if asset_name:
                        comp["asset"] = asset_name
                    components.append(comp)

        _append_catalog_links(cd.get("catalog_links") or {})

        # --- solution portal deep_link ---
        deep_link = cd.get("deep_link") or ""
        if deep_link:
            components.append(
                {
                    "type": "link",
                    "label": "View in Console",
                    "url": deep_link,
                    "link_type": "deep_link",
                }
            )

        # --- featured assets within solution entities ---
        # Solution companion_data has no top-level catalog_links; links live
        # inside assets[].  Only featured assets are expanded to keep the
        # component list manageable.
        for asset in cd.get("assets") or []:
            if not asset.get("is_featured"):
                continue
            asset_name = asset.get("name", "")
            _append_catalog_links(
                asset.get("catalog_links") or {}, asset_name=asset_name
            )

        # --- contacts ---
        contacts = cd.get("contacts") or {}
        owner = contacts.get("owner", "")
        if owner:
            components.append({"type": "contact", "role": "owner", "email": owner})
        for poc_email in filter(None, (contacts.get("poc") or "").split(";")):
            poc_email = poc_email.strip()
            if poc_email:
                components.append(
                    {"type": "contact", "role": "poc", "email": poc_email}
                )
        sponsor = contacts.get("sponsor", "")
        if sponsor:
            components.append({"type": "contact", "role": "sponsor", "email": sponsor})

        # --- client stories ---
        for story in cd.get("client_stories") or []:
            components.append(
                {
                    "type": "client_story",
                    "title": story.get("title", ""),
                    "description": story.get("description", ""),
                    "url": story.get("url", ""),
                }
            )

        # --- short description ---
        desc = (cd.get("description") or {}).get("short_description", "")
        if desc:
            components.append({"type": "description", "text": desc})

        return components

    @classmethod
    def _normalize_entities(cls, raw_entities: list[dict]) -> list[dict]:
        """Return a normalized entity list suitable for the ask_mode_context SSE event."""
        normalized: list[dict] = []
        for entity in raw_entities:
            cd = entity.get("companion_data") or {}
            name = cd.get("name") or entity.get("slug", "")
            normalized.append(
                {
                    "entity_type": entity.get("entity_type", ""),
                    "slug": entity.get("slug", ""),
                    "name": name,
                    "confidence": round(float(entity.get("confidence", 0)), 2),
                    "components": cls._normalize_entity_components(entity),
                }
            )
        return normalized

    # -- search query --------------------------------------------------------

    @staticmethod
    def _build_search_query(messages: list[ChatMessage]) -> str:
        """Extract a search query from the conversation messages.

        Uses the user messages to construct a focused query string for
        Enterprise Memory's vector similarity search.

        CHAT_CONTEXT and PROJECT_CONTEXT blocks are stripped before use so
        that document filenames and injected document content (which may
        contain SQL keywords) never reach the EM search_query validator.
        """
        user_texts: list[str] = []
        for msg in messages:
            if msg.role == "user" and msg.content:
                content = (
                    msg.content
                    if isinstance(msg.content, str)
                    else " ".join(
                        b.get("text", "") for b in msg.content if isinstance(b, dict)
                    )
                )
                # Strip embedded context blocks — they contain document content
                # and filenames that may trigger EM's SQL-injection validator.
                content = ContextBuilderService.clean_chat_context_from_content(content)
                content = ContextBuilderService.clean_project_context_from_content(
                    content
                )
                content = content.strip()
                if len(content) > 5:
                    user_texts.append(content[:500])

        if not user_texts:
            return ""

        return " ".join(user_texts[-3:])[:1000]

    async def _resolve_search_query(
        self,
        messages: list[ChatMessage],
        tenant_config: Optional["TenantConfig"] = None,
        for_method1: bool = False,
        conversation_summary: str | None = None,
    ) -> str:
        """Build a clean EM search query by summarising the full conversation.

        When *for_method1* is True the query is stripped of client/company names
        because Method1 contains general transformation templates, not client-
        specific content.  A query with 'AIG' or 'HDFC Bank' will miss the
        right template; a generic 'insurance claims modernization cloud-native'
        query will match it correctly.

        Resolution order:
          1. Build a full conversation transcript (user + assistant turns),
             stripping CHAT_CONTEXT/PROJECT_CONTEXT blocks so document content
             and filenames never reach the EM SQL-injection validator.
          2. If tenant_config is available, call the LLM with the full
             conversation to identify the user's primary enterprise
             transformation objective and return it as a concise search query.
             This is robust regardless of which turn a document was uploaded —
             the LLM synthesises intent from the whole conversation, not just
             the first or last message.
          3. Fall back to the first user message (stripped) if LLM is
             unavailable or returns an empty result.
        """
        # --- Build fallback from first user message (stripped) --------------
        fallback_query = self._build_search_query(messages)

        if tenant_config is None:
            return fallback_query or ""

        # --- Build full conversation transcript for LLM ---------------------
        turns: list[str] = []
        for msg in messages:
            if not msg.content:
                continue
            content = (
                msg.content
                if isinstance(msg.content, str)
                else " ".join(
                    b.get("text", "") for b in msg.content if isinstance(b, dict)
                )
            )
            # Strip embedded context blocks
            content = self.clean_chat_context_from_content(content)
            content = self.clean_project_context_from_content(content)
            # Skip injected context blocks added by the service itself
            for _marker in (
                "[ENTERPRISE MEMORY CONTEXT START]",
                "[CHAT DOCUMENTS CONTEXT START]",
                "[PROJECT DOCUMENTS CONTEXT START]",
                "[ASK MODE CONTEXT START]",
            ):
                if _marker in content:
                    content = ""
                    break
            content = content.strip()
            if len(content) > 10:
                role_label = "User" if msg.role == "user" else "Assistant"
                turns.append(f"[{role_label}] {content[:400]}")

        if not turns:
            return fallback_query or ""

        conversation_text = "\n".join(turns[-20:])  # last 20 turns, ~8000 chars max

        # Prepend conversation summary when available for richer context
        if conversation_summary:
            conversation_text = (
                f"[Conversation Summary]\n{conversation_summary}\n\n"
                f"{conversation_text}"
            )

        # If the user uploaded a document (via CHAT_CONTEXT or PROJECT_CONTEXT), extract
        # its injected content and include it in the prompt so the LLM can derive a
        # meaningful domain-specific search query even when the user's message is vague
        # (e.g. "Create solution plan journey").  Without this, the system message holding
        # doc content is skipped above (the [CHAT/PROJECT DOCUMENTS CONTEXT START] guard),
        # leaving the LLM with no domain signal → fabricated generic query → wrong Method1
        # document matched → no sa_plan → no context-based journey.
        _chat_doc_hint = self._extract_chat_doc_text(messages) if messages else ""
        _project_doc_hint = self._extract_project_doc_text(messages) if messages else ""
        # Combine both sources — both may be present simultaneously
        _doc_parts: list[str] = []
        if _chat_doc_hint:
            _doc_parts.append(f"[Chat-uploaded document]\n{_chat_doc_hint}")
        if _project_doc_hint:
            _doc_parts.append(f"[Project document]\n{_project_doc_hint}")
        _doc_hint = "\n\n".join(_doc_parts)[:1500]
        _client_name_rule = (
            "IMPORTANT: Do NOT include any client names, company names, or organisation "
            "names (e.g. AIG, HDFC Bank, Accenture) in the query. The query must be "
            "fully generic — domain, technology, and transformation type only. "
            "For example: 'insurance claims modernization cloud-native AI decisioning' "
            "instead of 'AIG insurance claims modernization'.\n"
            if for_method1
            else ""
        )

        # Instruction for vague/insufficient context detection
        _vagueness_instruction = (
            "IMPORTANT: Return 'INSUFFICIENT_CONTEXT' ONLY when the conversation is truly "
            "vague — i.e., the user sent ONLY a greeting (hi, hello), a single generic "
            "word (cloud, support, help), or a question with NO actionable specifics at all.\n"
            "Do NOT return INSUFFICIENT_CONTEXT if the user has stated:\n"
            "  - A clear ACTION (build, migrate, manage, monitor, create, design, implement, etc.)\n"
            "  - A clear DOMAIN or TECHNOLOGY (cloud infrastructure, servers, network, AI, etc.)\n"
            "  - A clear SCOPE or GOAL (ongoing basis, modernize, automate, optimize, etc.)\n"
            "If ANY of the above are present, extract a search query from what is given. "
            "Only return 'INSUFFICIENT_CONTEXT' for genuinely empty/vague messages.\n\n"
        )

        if _doc_hint:
            _doc_sources = " + ".join(
                (["chat-uploaded"] if _chat_doc_hint else [])
                + (["project"] if _project_doc_hint else [])
            )
            logger.info(
                "[CONTEXT_BUILDER] Including %d chars of %s document content "
                "in search query resolution prompt (for_method1=%s)",
                len(_doc_hint),
                _doc_sources,
                for_method1,
            )
            prompt = (
                "You are helping identify the primary enterprise transformation objective "
                "from a conversation between a user and an AI assistant.\n\n"
                f"{_client_name_rule}"
                f"{_vagueness_instruction}"
                "The user has provided document(s). Use the document excerpt(s) below PLUS "
                "the conversation to extract the user's core enterprise transformation "
                "goal as a concise semantic search query of 10-20 words. "
                "Focus on the industry, business domain, technology, and transformation "
                "type described in the documents. "
                "Return ONLY the search query — no explanation, no punctuation, no quotes.\n\n"
                f"Document Excerpt(s):\n{_doc_hint}\n\n"
                f"Conversation:\n{conversation_text}"
            )
        else:
            prompt = (
                "You are helping identify the primary enterprise transformation objective "
                "from a conversation between a user and an AI assistant.\n\n"
                f"{_client_name_rule}"
                f"{_vagueness_instruction}"
                "Based on the full conversation below, extract the user's core enterprise "
                "transformation goal as a concise semantic search query of 10-20 words. "
                "Focus on the business domain, technology, and transformation type. "
                "Return ONLY the search query — no explanation, no punctuation, no quotes.\n\n"
                f"Conversation:\n{conversation_text}"
            )

        result = await self._call_llm_for_synthesis(prompt, tenant_config)
        result = (result or "").strip()
        # Reject meta-statements the LLM returns when it can't find intent
        _rejection_phrases = (
            "insufficient information",
            "insufficient_context",
            "insufficient context",
            "cannot determine",
            "unable to determine",
            "not enough information",
            "no clear",
            "unclear",
        )
        if result and not any(p in result.lower() for p in _rejection_phrases):
            logger.info(
                "[CONTEXT_BUILDER] LLM-resolved search query (from full conversation): %s",
                result[:120],
            )
            return result[:1000]

        # Content-based rejection: LLM explicitly determined the user's intent
        # is too vague for a meaningful search query. Return empty to skip EM
        # retrieval — the main LLM will ask for clarification instead.
        if result:
            logger.info(
                "[CONTEXT_BUILDER] LLM determined intent is insufficient for EM query "
                "— skipping retrieval (response='%s')",
                result[:80],
            )
            return ""

        # Technical failure (LLM returned nothing) — use fallback
        logger.warning(
            "[CONTEXT_BUILDER] LLM query resolution returned empty — "
            "falling back to first user message",
        )
        return fallback_query or ""

    # -- project context parsing ---------------------------------------------

    _PROJECT_CONTEXT_RE = re.compile(
        r"<!--\s*PROJECT_CONTEXT\s*-->\s*(.*?)\s*<!--\s*PROJECT_CONTEXT_END\s*-->",
        re.DOTALL,
    )

    @staticmethod
    def parse_project_context(messages: list[ChatMessage]) -> ProjectContext | None:
        """Extract ``<!-- PROJECT_CONTEXT -->`` JSON from user messages.

        Scans all user messages (earliest first) for the HTML-comment-wrapped
        JSON block sent by the UI.  Returns a ``ProjectContext`` on success,
        or ``None`` if no block is found or parsing fails.
        """
        for msg in messages:
            if msg.role != "user":
                continue
            content = msg.text_content
            if not content:
                continue
            match = ContextBuilderService._PROJECT_CONTEXT_RE.search(content)
            if match:
                try:
                    data = json.loads(match.group(1))
                    ctx = ProjectContext(**data)
                    logger.info(
                        "[PROJECT_CONTEXT] Parsed — project=%s, client=%s, "
                        "description=%s, industry=%s, docs=%d",
                        ctx.project_name,
                        ctx.client,
                        ctx.project_description or "(none)",
                        ", ".join(ctx.industry) if ctx.industry else "(none)",
                        len(ctx.documents),
                    )
                    return ctx
                except (json.JSONDecodeError, Exception) as exc:
                    logger.warning(
                        "[PROJECT_CONTEXT] Failed to parse PROJECT_CONTEXT block: %s",
                        exc,
                    )
        return None

    @staticmethod
    def extract_project_context_presigned_urls(messages: list[ChatMessage]) -> list[str]:
        """Extract valid presigned URLs from ``<!-- PROJECT_CONTEXT -->`` blocks.

        Supported JSON keys (top-level):
        - ``presigned_urls`` (array)
        - ``presignedUrls`` (array)
        - ``presigned_url`` (single, treated as one-element array)

        Returns de-duplicated URLs in message order, preserving first appearance.
        """

        def _is_valid_url(value: str) -> bool:
            try:
                parsed = urlparse(value)
                return bool(parsed.scheme and parsed.netloc)
            except Exception:
                return False

        urls: list[str] = []
        seen: set[str] = set()
        singular_url_keys = (
            "presigned_url",
            "presignedUrl",
        )
        array_url_keys = ("presigned_urls", "presignedUrls")

        for msg in messages:
            if msg.role != "user":
                continue
            content = msg.text_content
            if not content:
                continue

            match = ContextBuilderService._PROJECT_CONTEXT_RE.search(content)
            if not match:
                continue

            try:
                data = json.loads(match.group(1))
            except (json.JSONDecodeError, Exception):
                continue

            if not isinstance(data, dict):
                continue

            # Top-level presigned URL keys
            for key in array_url_keys:
                candidates = data.get(key)
                if not isinstance(candidates, list):
                    continue
                for candidate in candidates:
                    if not isinstance(candidate, str):
                        continue
                    normalized = candidate.strip()
                    if normalized and _is_valid_url(normalized) and normalized not in seen:
                        seen.add(normalized)
                        urls.append(normalized)

            for key in singular_url_keys:
                candidate = data.get(key)
                if not isinstance(candidate, str):
                    continue
                normalized = candidate.strip()
                if normalized and _is_valid_url(normalized) and normalized not in seen:
                    seen.add(normalized)
                    urls.append(normalized)

            # Nested: documents[].presigned_urls / presigned_url
            documents = data.get("documents")
            if isinstance(documents, list):
                for doc in documents:
                    if not isinstance(doc, dict):
                        continue
                    for key in array_url_keys:
                        candidates = doc.get(key)
                        if not isinstance(candidates, list):
                            continue
                        for candidate in candidates:
                            if not isinstance(candidate, str):
                                continue
                            normalized = candidate.strip()
                            if normalized and _is_valid_url(normalized) and normalized not in seen:
                                seen.add(normalized)
                                urls.append(normalized)
                    for key in singular_url_keys:
                        candidate = doc.get(key)
                        if not isinstance(candidate, str):
                            continue
                        normalized = candidate.strip()
                        if normalized and _is_valid_url(normalized) and normalized not in seen:
                            seen.add(normalized)
                            urls.append(normalized)

        if urls:
            logger.info(
                "[PROJECT_CONTEXT] Presigned URL(s) detected in project context: count=%d",
                len(urls),
            )

        return urls

    @staticmethod
    def clean_project_context_from_content(content: str) -> str:
        """Strip ``<!-- PROJECT_CONTEXT -->`` block and ``<!-- USER_PROMPT_START -->``
        marker from a message's content, leaving only the user's actual prompt.
        """
        cleaned = ContextBuilderService._PROJECT_CONTEXT_RE.sub("", content)
        cleaned = re.sub(r"<!--\s*USER_PROMPT_START\s*-->", "", cleaned)
        return cleaned.strip()

    # -- chat context parsing ------------------------------------------------

    _CHAT_CONTEXT_RE = re.compile(
        r"<!--\s*CHAT_CONTEXT\s*-->\s*(.*?)\s*<!--\s*CHAT_CONTEXT_END\s*-->",
        re.DOTALL,
    )

    @staticmethod
    def parse_chat_context(messages: list[ChatMessage]) -> "ChatContext | None":
        """Extract all ``<!-- CHAT_CONTEXT -->`` blocks from user messages and merge them.

        Scans every user message so that files uploaded at any turn during the
        conversation are captured.  Duplicate ingestion IDs are deduplicated.
        Returns ``None`` only when no valid block exists anywhere in the history.
        """
        seen: dict[str, "ProjectDocument"] = {}
        for msg in messages:
            if msg.role != "user":
                continue
            content = msg.text_content
            if not content:
                continue
            for match in ContextBuilderService._CHAT_CONTEXT_RE.finditer(content):
                try:
                    data = json.loads(match.group(1))
                    ctx = ChatContext(**data)
                    for doc in ctx.documents:
                        seen[doc.ingestion_id] = doc
                except (json.JSONDecodeError, Exception) as exc:
                    logger.warning(
                        "[CHAT_CONTEXT] Failed to parse CHAT_CONTEXT block: %s",
                        exc,
                    )

        if not seen:
            return None

        merged = ChatContext(documents=list(seen.values()))
        logger.info(
            "[CHAT_CONTEXT] Parsed — %d unique doc(s) across conversation",
            len(merged.documents),
        )
        return merged

    @staticmethod
    def clean_chat_context_from_content(content: str) -> str:
        """Strip ``<!-- CHAT_CONTEXT -->`` block from a message's content."""
        cleaned = ContextBuilderService._CHAT_CONTEXT_RE.sub("", content)
        return cleaned.strip()

    @staticmethod
    def extract_chat_context_presigned_urls(messages: list[ChatMessage]) -> list[str]:
        """Extract valid presigned URLs from ``<!-- CHAT_CONTEXT -->`` blocks.

        Supported JSON keys (top-level):
        - ``presigned_urls`` (array)
        - ``presignedUrls`` (array)
        - ``presigned_url`` (single, treated as one-element array)

        Returns de-duplicated URLs in message order, preserving first appearance.
        """

        def _is_valid_url(value: str) -> bool:
            try:
                parsed = urlparse(value)
                return bool(parsed.scheme and parsed.netloc)
            except Exception:
                return False

        urls: list[str] = []
        seen: set[str] = set()
        singular_url_keys = (
            "presigned_url",
            "presignedUrl",
        )
        array_url_keys = ("presigned_urls", "presignedUrls")

        for msg in messages:
            if msg.role != "user":
                continue
            content = msg.text_content
            if not content:
                continue

            for match in ContextBuilderService._CHAT_CONTEXT_RE.finditer(content):
                try:
                    data = json.loads(match.group(1))
                except (json.JSONDecodeError, Exception):
                    continue

                if not isinstance(data, dict):
                    continue

                # Top-level presigned URL keys
                for key in array_url_keys:
                    candidates = data.get(key)
                    if not isinstance(candidates, list):
                        continue
                    for candidate in candidates:
                        if not isinstance(candidate, str):
                            continue
                        normalized = candidate.strip()
                        if normalized and _is_valid_url(normalized) and normalized not in seen:
                            seen.add(normalized)
                            urls.append(normalized)

                for key in singular_url_keys:
                    candidate = data.get(key)
                    if not isinstance(candidate, str):
                        continue
                    normalized = candidate.strip()
                    if normalized and _is_valid_url(normalized) and normalized not in seen:
                        seen.add(normalized)
                        urls.append(normalized)

                # Nested: documents[].presigned_urls / presigned_url
                documents = data.get("documents")
                if isinstance(documents, list):
                    for doc in documents:
                        if not isinstance(doc, dict):
                            continue
                        for key in array_url_keys:
                            candidates = doc.get(key)
                            if not isinstance(candidates, list):
                                continue
                            for candidate in candidates:
                                if not isinstance(candidate, str):
                                    continue
                                normalized = candidate.strip()
                                if normalized and _is_valid_url(normalized) and normalized not in seen:
                                    seen.add(normalized)
                                    urls.append(normalized)
                        for key in singular_url_keys:
                            candidate = doc.get(key)
                            if not isinstance(candidate, str):
                                continue
                            normalized = candidate.strip()
                            if normalized and _is_valid_url(normalized) and normalized not in seen:
                                seen.add(normalized)
                                urls.append(normalized)

        if urls:
            logger.info(
                "[CHAT_CONTEXT] Presigned URL(s) detected in chat context: count=%d",
                len(urls),
            )

        return urls

    @staticmethod
    def extract_chat_context_presigned_url(messages: list[ChatMessage]) -> str | None:
        """Backward-compatible helper returning the latest presigned URL."""
        urls = ContextBuilderService.extract_chat_context_presigned_urls(messages)
        return urls[-1] if urls else None

    @staticmethod
    def _extract_chat_doc_text(messages: list) -> str:
        """Extract uploaded document text from [CHAT DOCUMENTS CONTEXT START/END] blocks in messages."""
        _CHAT_DOC_RE = re.compile(
            r"\[CHAT DOCUMENTS CONTEXT START\](.*?)\[CHAT DOCUMENTS CONTEXT END\]",
            re.DOTALL,
        )
        parts: list[str] = []
        for msg in messages:
            content = msg.content if isinstance(msg.content, str) else ""
            if not content and hasattr(msg, "text_content"):
                content = msg.text_content or ""
            for m in _CHAT_DOC_RE.finditer(content):
                text = m.group(1).strip()
                if text:
                    parts.append(text)
        return "\n\n".join(parts)

    @staticmethod
    def _extract_project_doc_text(messages: list) -> str:
        """Extract project document text from [PROJECT DOCUMENTS CONTEXT START/END] blocks in messages."""
        _PROJECT_DOC_RE = re.compile(
            r"\[PROJECT DOCUMENTS CONTEXT START\](.*?)\[PROJECT DOCUMENTS CONTEXT END\]",
            re.DOTALL,
        )
        parts: list[str] = []
        for msg in messages:
            content = msg.content if isinstance(msg.content, str) else ""
            if not content and hasattr(msg, "text_content"):
                content = msg.text_content or ""
            for m in _PROJECT_DOC_RE.finditer(content):
                text = m.group(1).strip()
                if text:
                    parts.append(text)
        return "\n\n".join(parts)

    @staticmethod
    def build_doc_domain_hint(chat_doc_ctx: str, messages: list) -> str:
        """Build a short, prominent planning hint injected into the system message.

        This appears BEFORE the skill file so the LLM sees it immediately and
        generates domain-specific step names instead of generic ones.
        """
        if not chat_doc_ctx:
            return ""

        # Extract key signals from the document block
        _STEP_RE = re.compile(
            r"\b(\d+)[- ]step(?:s)?\b|\b(\d+)\s+steps?\b", re.IGNORECASE
        )
        step_count: int | None = None
        for msg in reversed(messages):
            if msg.role != "user":
                continue
            content = msg.content if isinstance(msg.content, str) else ""
            if not content and hasattr(msg, "text_content"):
                content = msg.text_content or ""
            # Strip CHAT_CONTEXT block before scanning
            content = ContextBuilderService.clean_chat_context_from_content(content)
            m = _STEP_RE.search(content)
            if m:
                count = int(m.group(1) or m.group(2))
                if 1 <= count <= 50:
                    step_count = count
                    break

        step_line = (
            f"\nSTEP COUNT: The user explicitly requested {step_count} steps. "
            "The EXECUTION_PAYLOAD MUST contain EXACTLY this many steps — no more, no less."
            if step_count
            else ""
        )

        # Extract up to 1200 chars of raw document text for the hint
        _START = "[CHAT DOCUMENTS CONTEXT START]"
        _END = "[CHAT DOCUMENTS CONTEXT END]"
        doc_text = ""
        s = chat_doc_ctx.find(_START)
        e = chat_doc_ctx.find(_END)
        if s != -1 and e != -1:
            doc_text = chat_doc_ctx[s + len(_START) : e].strip()[:1200]
        elif chat_doc_ctx.strip():
            doc_text = chat_doc_ctx.strip()[:1200]

        if not doc_text:
            return ""

        return (
            "[PLANNING INSTRUCTIONS — READ BEFORE GENERATING ANY PLAN]\n"
            "The user has uploaded a document. The full content is in "
            "[CHAT DOCUMENTS CONTEXT START/END] below.\n"
            "You MUST:\n"
            "1. Read the document content and identify the CLIENT NAME, INDUSTRY, "
            "and PRIMARY OBJECTIVE before writing any step.\n"
            "2. Generate journey step names that are SPECIFIC to this document's "
            "domain — insurance claims, mainframe, cloud migration, etc. "
            "Generic step names such as 'Requirements Gathering & Analysis', "
            "'Solution Architecture Design', or 'Implementation & Validation' are "
            "FORBIDDEN when document context is present.\n"
            "3. If the document reveals the client name (e.g. 'AIG | Claims "
            "Processing Modernization'), emit ConversationTitle with that name "
            "and do NOT ask for client/organisation name in freeTextLabel."
            f"{step_line}\n"
            "[END PLANNING INSTRUCTIONS]\n"
        )

    @staticmethod
    def _extract_requested_step_count(messages: list) -> int | None:
        """Parse user messages for an explicit step count request (e.g. '3 steps', '5-step plan')."""
        _STEP_RE = re.compile(
            r"\b(\d+)[- ]step(?:s)?\b|\b(\d+)\s+steps?\b", re.IGNORECASE
        )
        for msg in reversed(messages):
            if msg.role != "user":
                continue
            content = msg.content if isinstance(msg.content, str) else ""
            if not content and hasattr(msg, "text_content"):
                content = msg.text_content or ""
            m = _STEP_RE.search(content)
            if m:
                count = int(m.group(1) or m.group(2))
                if 1 <= count <= 50:
                    return count
        return None

    # -- chat document retrieval ---------------------------------------------

    async def retrieve_chat_documents(
        self,
        chat_context: "ChatContext",
        messages: list[ChatMessage],
        subject_token: str | None = None,
        transaction_id: str | None = None,
        product_caller: str | None = None,
        tenant_config: Optional["TenantConfig"] = None,
        trace_id: str | None = None,
    ) -> str:
        """Retrieve chat-uploaded document context from Enterprise Memory.

        Mirrors ``retrieve_project_documents`` but uses the chat context's
        document list with no project metadata.  Reuses the top-level
        ``project_context`` EM config (same collection, same auth).
        """
        if not chat_context.documents:
            return ""

        cache_key = frozenset(doc.ingestion_id for doc in chat_context.documents)
        cached = self._project_doc_cache.get(cache_key)
        if cached is not None:
            self._project_doc_cache.move_to_end(cache_key)
            logger.info(
                "[CHAT_CONTEXT] Cache hit — returning %d chars (key=%s)",
                len(cached),
                list(cache_key)[:3],
            )
            return cached

        pc_cfg = self._config.chat_context
        if not pc_cfg.enabled or pc_cfg.enterprise_memory is None:
            logger.warning(
                "[CHAT_CONTEXT] project_context EM config is disabled or missing — "
                "skipping chat document retrieval"
            )
            return ""

        source = ContextSourceConfig(
            name="chat_documents",
            enabled=True,
            priority=1,
            applicable_phases=list(JourneyPhase),
            requires_synthesis=False,
            enterprise_memory=pc_cfg.enterprise_memory,
        )

        # For chat document retrieval the EM search is scoped by ingestion_id
        # (i.e., we are retrieving chunks from a SPECIFIC uploaded document).
        # A full LLM-resolved search query is unnecessary and expensive here —
        # use the raw user message text directly. If the user message is too
        # short or absent, fall back to a generic extraction query.
        search_query = self._build_search_query(messages)
        if not search_query:
            search_query = "extract key information from the uploaded document"
            logger.info(
                "[CHAT_CONTEXT] No user text for query — using generic fallback "
                "for ingestion-scoped retrieval"
            )
        else:
            logger.info(
                "[CHAT_CONTEXT] Using raw user message as search query (no LLM "
                "resolution needed for ingestion-scoped retrieval): %s",
                search_query[:120],
            )
        em_token = self._exchange_token(subject_token, [source])

        ingestion_ids = [doc.ingestion_id for doc in chat_context.documents]
        logger.info(
            "[CHAT_CONTEXT] Retrieving %d doc(s) in a single EM call — ingestion_id=%s",
            len(ingestion_ids),
            ingestion_ids,
        )

        result = await self._retrieve_from_source(
            source,
            search_query,
            em_token,
            transaction_id,
            product_caller,
            ingestion_id=ingestion_ids,
            trace_id=trace_id,
        )

        if not result or (not result.llm_response and not result.chunks):
            logger.info("[CHAT_CONTEXT] No document content retrieved from EM")
            return ""

        logger.info(
            "[CHAT_CONTEXT] Retrieved — llm_response=%d chars, chunks=%d",
            len(result.llm_response) if result.llm_response else 0,
            len(result.chunks),
        )

        parts: list[str] = ["[CHAT DOCUMENTS CONTEXT START]"]
        # Always use raw chunks for chat documents — llm_response is EM's
        # attempt to answer the search query using the document, which fails
        # when the query is vague.  The raw chunks contain the actual document
        # content the LLM needs.
        chunk_texts = []
        for chunk in result.chunks:
            text = (
                chunk.get("chunk_text")
                or chunk.get("text")
                or chunk.get("content")
                or ""
            )
            if text:
                chunk_texts.append(text.strip())
        if chunk_texts:
            parts.extend(chunk_texts)
        elif result.llm_response:
            # Fallback: no chunks but llm_response present
            parts.append(result.llm_response)
        parts.append("[CHAT DOCUMENTS CONTEXT END]")

        formatted = "\n\n".join(parts)
        logger.info(
            "[CHAT_CONTEXT] Document context ready — %d doc(s), %d chars",
            len(ingestion_ids),
            len(formatted),
        )

        self._project_doc_cache[cache_key] = formatted
        if len(self._project_doc_cache) > self._project_doc_cache_max:
            self._project_doc_cache.popitem(last=False)

        return formatted

    # -- project document retrieval ------------------------------------------

    async def retrieve_project_documents(
        self,
        project_context: ProjectContext,
        messages: list[ChatMessage],
        subject_token: str | None = None,
        transaction_id: str | None = None,
        product_caller: str | None = None,
        trace_id: str | None = None,
    ) -> str:
        """Retrieve project document context from Enterprise Memory using ingestion IDs.

        Uses the top-level ``project_context`` config (mandatory, not
        subject to retrieval strategy or priority).  Calls the EM retrieval
        API for each ingestion ID in the project context.  Returns a
        formatted context block using ``llm_response`` from each retrieval
        result, or an empty string if nothing was retrieved.

        Results are cached by the set of ingestion IDs so that subsequent
        turns within the same conversation reuse the cached context without
        making redundant EM API calls.
        """
        if not project_context.documents:
            return ""

        # --- cache lookup (keyed by ingestion ID set) -----------------------
        cache_key = frozenset(doc.ingestion_id for doc in project_context.documents)
        cached = self._project_doc_cache.get(cache_key)
        if cached is not None:
            # Move to end so LRU eviction works correctly
            self._project_doc_cache.move_to_end(cache_key)
            logger.info(
                "[PROJECT_CONTEXT] Cache hit — returning %d chars (key=%s)",
                len(cached),
                list(cache_key)[:3],
            )
            return cached

        pc_cfg = self._config.project_context
        if not pc_cfg.enabled or pc_cfg.enterprise_memory is None:
            logger.warning(
                "[PROJECT_CONTEXT] project_context is disabled or has no EM config — "
                "skipping document retrieval"
            )
            return ""

        # Build a synthetic ContextSourceConfig so we can reuse _retrieve_from_source
        source = ContextSourceConfig(
            name="project_documents",
            enabled=True,
            priority=1,
            applicable_phases=list(JourneyPhase),
            requires_synthesis=False,
            enterprise_memory=pc_cfg.enterprise_memory,
        )

        # For project document retrieval, prefer the project description/name
        # over the user's conversational message (which may be a generic greeting
        # or save confirmation like "The project has been successfully saved.").
        search_query = (
            project_context.project_description
            or project_context.project_name
            or await self._resolve_search_query(messages)
        )
        # Safety net: EM API rejects empty queries. Since we have ingestion_ids,
        # use a generic extraction query as last resort.
        if not search_query:
            search_query = "extract key information from the project document"
            logger.info(
                "[PROJECT_CONTEXT] Search query was empty — using generic fallback "
                "for ingestion-scoped retrieval"
            )

        em_token = self._exchange_token(subject_token, [source])

        ingestion_ids = [doc.ingestion_id for doc in project_context.documents]
        logger.info(
            "[PROJECT_CONTEXT] Retrieving %d doc(s) in a single EM call — ingestion_id=%s",
            len(ingestion_ids),
            ingestion_ids,
        )

        result = await self._retrieve_from_source(
            source,
            search_query,
            em_token,
            transaction_id,
            product_caller,
            ingestion_id=ingestion_ids,
            source_id=project_context.project_id or None,
            trace_id=trace_id,
        )

        if not result or (not result.llm_response and not result.chunks):
            logger.info("[PROJECT_CONTEXT] No document content retrieved from EM")
            return ""

        logger.info(
            "[PROJECT_CONTEXT] Retrieved — llm_response=%d chars, chunks=%d",
            len(result.llm_response) if result.llm_response else 0,
            len(result.chunks),
        )

        parts: list[str] = ["[PROJECT DOCUMENTS CONTEXT START]"]
        if result.llm_response:
            parts.append(result.llm_response)
        elif result.chunks:
            for chunk in result.chunks:
                text = (
                    chunk.get("chunk_text")
                    or chunk.get("text")
                    or chunk.get("content")
                    or ""
                )
                if text:
                    parts.append(text.strip())
        parts.append("[PROJECT DOCUMENTS CONTEXT END]")

        formatted = "\n\n".join(parts)
        logger.info(
            "[PROJECT_CONTEXT] Document context ready — %d doc(s), %d chars",
            len(ingestion_ids),
            len(formatted),
        )

        # --- cache write ----------------------------------------------------
        self._project_doc_cache[cache_key] = formatted
        if len(self._project_doc_cache) > self._project_doc_cache_max:
            self._project_doc_cache.popitem(last=False)  # evict oldest
        logger.info(
            "[PROJECT_CONTEXT] Cached result (key=%s, cache_size=%d)",
            list(cache_key)[:3],
            len(self._project_doc_cache),
        )

        return formatted

    # -- token exchange ------------------------------------------------------

    @staticmethod
    def _exchange_token(
        subject_token: str | None,
        sources: list[ContextSourceConfig],
    ) -> str | None:
        """Resolve a Bearer token for Enterprise Memory calls.

        Delegates to the shared ``resolve_em_token`` helper which handles
        OBO exchange (Keycloak enabled) and ``EM_STATIC_TOKEN`` fallback
        (Keycloak disabled / local testing).
        """
        from reinvention_ai_auth_shim.keycloak import resolve_em_token

        audiences = {s.enterprise_memory.auth_audience for s in sources}
        if len(audiences) != 1:
            logger.warning(
                "[CONTEXT_BUILDER] Multiple distinct auth audiences across sources: %s. "
                "Using the first source's audience only.",
                audiences,
            )

        audience = next(iter(audiences))
        return resolve_em_token(subject_token, audience)

    # -- retrieval strategies ------------------------------------------------

    async def _retrieve_priority(
        self,
        sources: list[ContextSourceConfig],
        query: str,
        token: str | None,
        transaction_id: str | None,
        product_caller: str | None,
        trace_id: str | None = None,
    ) -> list[RetrievedContext]:
        """Priority strategy: return results from the first source that succeeds."""
        for source in sources:
            result = await self._retrieve_from_source(
                source, query, token, transaction_id, product_caller, trace_id=trace_id
            )
            if result and result.chunks:
                return [result]
        return []

    async def _retrieve_ask_mode_priority(
        self,
        sources: list[ContextSourceConfig],
        query: str,
        token: str | None,
        transaction_id: str | None,
        product_caller: str | None,
        trace_id: str | None = None,
    ) -> list[RetrievedContext]:
        """Ask-mode priority with knowledge-gap fallback.

        Like ``_retrieve_priority``, sources are tried in priority order and
        the first successful result is returned.  Fallback logic:

        - If ``llm_response`` is present: check if it indicates insufficient
          information (knowledge gap). If yes, skip this source and try next.
        - If ``llm_response`` is absent or empty: fall back to similarity-based
          confidence check (avg similarity below ASK_MODE_MIN_SIMILARITY).
        """
        _min_sim = float(os.getenv("ASK_MODE_MIN_SIMILARITY", "50"))

        for source in sources:
            result = await self._retrieve_from_source(
                source, query, token, transaction_id, product_caller, trace_id=trace_id
            )
            if result and result.chunks:
                logger.info(
                    "[ASK_MODE] Source '%s' returned %d chunks, %d entities, "
                    "has_llm_response=%s",
                    source.name,
                    len(result.chunks),
                    len(result.entities) if result.entities else 0,
                    bool(result.llm_response),
                )
                # ── Primary fallback: llm_response-based knowledge-gap check ──
                if result.llm_response:
                    logger.info(
                        "[ASK_MODE] Source '%s' llm_response (first 500 chars): %s",
                        source.name,
                        result.llm_response[:500],
                    )
                    if self._is_knowledge_gap_response(result.llm_response):
                        logger.info(
                            "[ASK_MODE] Source '%s' returned a knowledge-gap "
                            "llm_response — falling back to next source",
                            source.name,
                        )
                        continue
                    # llm_response present and valid → use this source
                    return [result]

                # ── Secondary fallback: similarity-based (no llm_response) ────
                avg_sim = self._compute_result_avg_similarity(result)
                if avg_sim > 0 and avg_sim < _min_sim:
                    logger.info(
                        "[ASK_MODE] Source '%s' returned low confidence "
                        "(avg_similarity=%.1f%%, threshold=%.1f%%) "
                        "— falling back to next source",
                        source.name,
                        avg_sim,
                        _min_sim,
                    )
                    continue

                return [result]
        return []

    @staticmethod
    def _compute_result_avg_similarity(result: "RetrievedContext") -> float:
        """Compute average similarity score from a RetrievedContext's chunks/entities."""
        similarities: list[float] = []

        # Method1 with llm_response: treat as 100% confidence
        if result.method_one_retrieval and result.llm_response:
            return 100.0

        # ARC entities: use confidence field
        if result.entities:
            for entity in result.entities:
                confidence = entity.get("confidence")
                if confidence is not None:
                    try:
                        similarities.append(float(confidence))
                    except (ValueError, TypeError):
                        pass

        # Raw chunks: use similarity_percentage or cosine_similarity
        if not similarities:
            for chunk in result.chunks:
                sim = chunk.get("similarity_percentage") or chunk.get(
                    "cosine_similarity"
                )
                if sim is not None:
                    try:
                        sim_val = float(sim)
                        if sim_val <= 1.0:
                            sim_val *= 100
                        similarities.append(sim_val)
                    except (ValueError, TypeError):
                        pass

        return sum(similarities) / len(similarities) if similarities else 0.0

    @staticmethod
    def _is_knowledge_gap_response(llm_response: str | None) -> bool:
        """Return True if the llm_response is empty or indicates no useful answer."""
        if not llm_response:
            return True
        _lower = llm_response.strip().lower()
        _gap_phrases = (
            "do not contain sufficient information",
            "does not contain sufficient information",
            "insufficient information",
            "no relevant information",
            "unable to find",
            "could not find",
            "no information available",
            "not enough information",
            "cannot answer",
            "unable to answer",
        )
        return any(phrase in _lower for phrase in _gap_phrases)

    async def _retrieve_sequential(
        self,
        sources: list[ContextSourceConfig],
        query: str,
        token: str | None,
        transaction_id: str | None,
        product_caller: str | None,
        trace_id: str | None = None,
    ) -> list[RetrievedContext]:
        """Sequential fallback: try each source in order, stop at first success."""
        for source in sources:
            result = await self._retrieve_from_source(
                source, query, token, transaction_id, product_caller, trace_id=trace_id
            )
            if result and result.chunks:
                return [result]
        return []

    async def _retrieve_union(
        self,
        sources: list[ContextSourceConfig],
        query: str,
        token: str | None,
        transaction_id: str | None,
        product_caller: str | None,
        trace_id: str | None = None,
    ) -> list[RetrievedContext]:
        """Union strategy: query all sources in parallel, merge all results."""
        tasks = [
            self._retrieve_from_source(s, query, token, transaction_id, product_caller, trace_id=trace_id)
            for s in sources
        ]
        all_results = await asyncio.gather(*tasks, return_exceptions=True)

        merged: list[RetrievedContext] = []
        for i, result in enumerate(all_results):
            if isinstance(result, Exception):
                logger.error(
                    "[CONTEXT_BUILDER] Source '%s' failed: %s",
                    sources[i].name,
                    result,
                )
                continue
            if result and result.chunks:
                merged.append(result)
        return merged

    # -- single-source retrieval ---------------------------------------------

    # -- Genwizard ACN OpenAI retrieval helpers -----------------------------

    async def _genwiz_fetch_token(
        self,
        auth_token_url: str,
        username_env_var: str,
        password_env_var: str,
    ) -> str:
        """Fetch a fresh Genwiz apiToken from the auth endpoint.

        Credentials are read from environment variables at call time and
        never stored.  The returned token is cached by the caller.
        """
        username = os.environ.get(username_env_var, "")
        password = os.environ.get(password_env_var, "")
        if not username or not password:
            raise RuntimeError(
                f"[GENWIZ] Credentials not set — expected env vars "
                f"{username_env_var!r} and {password_env_var!r}."
            )
        payload = {"username": username, "password": password}
        logger.info("[GENWIZ] Fetching token from %s", auth_token_url)
        async with aiohttp.ClientSession() as session:
            async with session.post(
                auth_token_url,
                json=payload,
                headers={"Content-Type": "application/json"},
                allow_redirects=True,
                timeout=aiohttp.ClientTimeout(total=30),
            ) as resp:
                if resp.status != 200:
                    body = await resp.text()
                    raise RuntimeError(
                        f"[GENWIZ] Auth API returned HTTP {resp.status}: {body[:300]}"
                    )
                data = await resp.json()

        raw_token = data.get("token")
        if not raw_token:
            raise RuntimeError(
                f"[GENWIZ] Auth response missing 'token' field: {str(data)[:200]}"
            )
        expiration_str = data.get("expirationDate", "")
        try:
            # Format: DD-MM-YYYYTHH:MM:SSZ  (day-first, Z suffix = UTC)
            expiry_dt = datetime.strptime(expiration_str, "%d-%m-%YT%H:%M:%SZ").replace(
                tzinfo=timezone.utc
            )
            expires_at = expiry_dt.timestamp() - 60  # 60 s safety buffer
        except (ValueError, TypeError):
            logger.warning(
                "[GENWIZ] Could not parse expirationDate %r — using 50-min TTL fallback",
                expiration_str,
            )
            expires_at = time.time() + 3000  # 50 min fallback TTL

        self._genwiz_token_cache[auth_token_url] = (raw_token, expires_at)
        logger.info(
            "[GENWIZ] Token fetched and cached (expires ~%s UTC)",
            datetime.fromtimestamp(expires_at, tz=timezone.utc).isoformat(),
        )
        return raw_token

    async def _genwiz_get_token(self, em: "EnterpriseMemorySourceConfig") -> str:
        """Return a valid Genwiz apiToken, re-fetching if expired."""
        auth_url = em.genwiz_auth_token_url
        if not auth_url:
            raise RuntimeError(
                "[GENWIZ] genwiz_auth_token_url is not configured for this source."
            )
        cached = self._genwiz_token_cache.get(auth_url)
        if cached:
            token, expires_at = cached
            if time.time() < expires_at:
                return token
        async with self._genwiz_token_lock:
            # Double-check after acquiring lock (another coroutine may have refreshed)
            cached = self._genwiz_token_cache.get(auth_url)
            if cached:
                token, expires_at = cached
                if time.time() < expires_at:
                    return token
            return await self._genwiz_fetch_token(
                auth_url,
                em.genwiz_auth_username_env_var,
                em.genwiz_auth_password_env_var,
            )

    _GENWIZ_CONFIDENCE_RE = re.compile(r"\(Confidence:(\d+)%\)", re.IGNORECASE)
    # Matches the trailing "Source:XXX (Confidence:N%)" annotation the Genwiz API
    # appends to every result — including valid responses where the data came from
    # a live DB query rather than a stored document (Source:None, Confidence:0%).
    # Stripping it prevents false knowledge-gap detection.
    _GENWIZ_SOURCE_SUFFIX_RE = re.compile(
        r"\n?Source:[^\n]*\(Confidence:\d+%\)\s*$", re.IGNORECASE
    )

    async def _retrieve_from_genwiz(
        self,
        source: "ContextSourceConfig",
        search_query: str,
    ) -> "RetrievedContext":
        """Call the Genwizard ACN OpenAI search endpoint.

        Endpoint: POST {em.base_url}
        Auth: apiToken header obtained via username/password token exchange.
        Request: { "question": search_query, "index": em.classification_context }
        Response: { "result": [...], "followup_questions": [...], "filter_suggestions": {...} }

        The ``result`` array items are mapped to the standard chunk format so
        the rest of the context builder pipeline (formatting, gap detection,
        similarity checks) works without modification.
        """
        em = source.enterprise_memory
        try:
            api_token = await self._genwiz_get_token(em)
        except Exception as exc:
            logger.error("[GENWIZ] Token acquisition failed for '%s': %s", source.name, exc)
            return RetrievedContext(
                source_name=source.name,
                classification_context=em.classification_context,
                search_query=search_query,
                error=str(exc),
            )

        url = em.base_url
        payload = {"question": search_query, "index": em.classification_context}
        headers = {
            "Content-Type": "application/json",
            "apiToken": api_token,
        }
        logger.info(
            "[GENWIZ] Calling search API — url=%s, index=%s, query=%s",
            url,
            em.classification_context,
            search_query[:300],
        )
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    url,
                    json=payload,
                    headers=headers,
                    allow_redirects=True,
                    timeout=aiohttp.ClientTimeout(total=em.timeout),
                ) as resp:
                    if resp.status != 200:
                        body = await resp.text()
                        logger.error(
                            "[GENWIZ] Search API error for '%s': %d — %s",
                            source.name,
                            resp.status,
                            body[:300],
                        )
                        return RetrievedContext(
                            source_name=source.name,
                            classification_context=em.classification_context,
                            search_query=search_query,
                            error=f"HTTP {resp.status}",
                        )
                    data = await resp.json()

            # The API has been observed to return two shapes:
            #   1. {"result": [...], "followup_questions": [...], ...}
            #   2. [...]  (a bare JSON array of result strings)
            # Handle both so a schema change on the provider side doesn't
            # crash the whole retrieval pipeline.
            if isinstance(data, list):
                results: list[str] = data
            elif isinstance(data, dict):
                results = data.get("result", [])
            else:
                results = [str(data)]
            if not isinstance(results, list):
                results = [str(results)]

            chunks: list[dict] = []
            for item in results:
                text = str(item)
                match = self._GENWIZ_CONFIDENCE_RE.search(text)
                confidence = int(match.group(1)) if match else 100
                chunks.append({"chunk_text": text, "similarity_percentage": confidence})

            # Strip the trailing "Source:XXX (Confidence:N%)" annotation before
            # using the first result as llm_response.  The API always appends this
            # suffix — even for valid, substantive answers (Confidence:0% means the
            # data came from a DB lookup, NOT that the answer is a knowledge gap).
            # After stripping, an empty or blank response signals a real gap.
            first_result_clean: str | None = None
            if results:
                first_result_clean = self._GENWIZ_SOURCE_SUFFIX_RE.sub("", results[0]).strip()
                if not first_result_clean:
                    first_result_clean = None  # triggers gap path

            logger.info(
                "[GENWIZ] '%s' returned %d result(s), llm_response_len=%s",
                source.name,
                len(chunks),
                len(first_result_clean) if first_result_clean else 0,
            )
            return RetrievedContext(
                source_name=source.name,
                classification_context=em.classification_context,
                chunks=chunks,
                total_results=len(chunks),
                search_query=search_query,
                llm_response=first_result_clean,
            )

        except asyncio.TimeoutError:
            logger.error("[GENWIZ] Timeout calling search API for '%s'", source.name)
            return RetrievedContext(
                source_name=source.name,
                classification_context=em.classification_context,
                search_query=search_query,
                error="timeout",
            )
        except Exception as exc:
            logger.error(
                "[GENWIZ] Error calling search API for '%s': %s",
                source.name,
                exc,
                exc_info=True,
            )
            return RetrievedContext(
                source_name=source.name,
                classification_context=em.classification_context,
                search_query=search_query,
                error=str(exc),
            )

    # -- Enterprise Memory retrieval ----------------------------------------

    async def _retrieve_from_source(
        self,
        source: ContextSourceConfig,
        search_query: str,
        token: str | None,
        transaction_id: str | None,
        product_caller: str | None,
        ingestion_id: str | list[str] | None = None,
        source_id: str | None = None,
        trace_id: str | None = None,
    ) -> RetrievedContext | None:
        """Call Enterprise Memory ``POST /v1/retrieval`` for a single source.

        When *ingestion_id* is a string it scopes retrieval to that single document.
        When *ingestion_id* is a list, EM searches across all listed documents in a
        single call (the EM API accepts ingestion_id as either a string or a list).
        When *source_id* is provided (mapped from project_id) it is also included.
        """
        em = source.enterprise_memory

        # Genwiz ACN OpenAI search — completely different endpoint and auth;
        # short-circuit before the standard EM path.
        if em.genwiz_retrieval:
            return await self._retrieve_from_genwiz(source, search_query)

        url = f"{em.base_url.rstrip('/')}/v1/retrieval"

        # Validate optional headers before sending to EM
        from utils.validation import sanitize_product_caller, sanitize_trace_id, sanitize_transaction_id

        headers: dict[str, str] = {
            "Content-Type": "application/json",
            "Accept": "application/json",
            "tenant-id": em.tenant_id,
            "classification-context": em.classification_context,
            "language": em.language,
            "x-productCaller": sanitize_product_caller(product_caller, logger=logger),
            "x-transactionId": sanitize_transaction_id(transaction_id, logger=logger),
            "trace-id": sanitize_trace_id(trace_id, logger=logger),
        }
        if token:
            headers["authorization"] = f"Bearer {token}"

        payload = {
            "search_query": search_query,
            "chunk_limit": em.chunk_limit,
            "filter_criteria": {
                "similarity_percentage": em.similarity_percentage,
            },
        }

        # Add method_one_retrieval flag if this is a Method One source
        if em.method_one_retrieval:
            payload["method_one_retrieval"] = True

        # Add arc_retrieval flag so EM resolves entities with companion_summary + companion_data
        if em.arc_retrieval:
            payload["arc_retrieval"] = True

        # Add ingestion_id when retrieving a specific document (project docs)
        if ingestion_id:
            payload["ingestion_id"] = ingestion_id

        # Add source_id (mapped from project_id) when available
        if source_id:
            payload["source_id"] = source_id

        # Log API request in debug mode for Method One calls
        logger.info(
            "[CONTEXT_BUILDER] EM API call — api=POST /v1/retrieval, source='%s', url=%s, trace_id=%s, x_transaction_id=%s, x_product_caller=%s",
            source.name,
            url,
            headers.get("trace-id"),
            headers.get("x-transactionId"),
            headers.get("x-productCaller"),
        )
        if em.method_one_retrieval:
            logger.debug(
                "[CONTEXT_BUILDER][METHOD1] API Request — url=%s, headers=%s, payload=%s",
                url,
                {
                    k: ("Bearer ***" if k == "authorization" else v)
                    for k, v in headers.items()
                },
                payload,
            )
        else:
            logger.info(
                "[CONTEXT_BUILDER] Retrieving from '%s' — api=POST /v1/retrieval, url=%s, tenant=%s, "
                "context=%s, chunk_limit=%d, similarity_pct=%d, auth=%s, "
                "trace_id=%s, x_transaction_id=%s, x_product_caller=%s",
                source.name,
                url,
                em.tenant_id,
                em.classification_context,
                em.chunk_limit,
                em.similarity_percentage,
                "Bearer ***" if token else "none",
                headers.get("trace-id"),
                headers.get("x-transactionId"),
                headers.get("x-productCaller"),
            )
            logger.info(
                "[CONTEXT_BUILDER] Search query for '%s': %s",
                source.name,
                search_query[:300],
            )

        logger.info(
            "[CONTEXT_BUILDER] EM outgoing headers — source='%s', trace-id=%s, x-transactionId=%s, x-productCaller=%s",
            source.name,
            headers.get("trace-id"),
            headers.get("x-transactionId"),
            headers.get("x-productCaller"),
        )

        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    url,
                    json=payload,
                    headers=headers,
                    timeout=aiohttp.ClientTimeout(total=em.timeout),
                ) as resp:
                    if resp.status != 200:
                        body = await resp.text()
                        logger.error(
                            "[CONTEXT_BUILDER] EM API error for '%s': %d — %s",
                            source.name,
                            resp.status,
                            body[:300],
                        )
                        return RetrievedContext(
                            source_name=source.name,
                            classification_context=em.classification_context,
                            search_query=search_query,
                            error=f"HTTP {resp.status}",
                        )

                    data = await resp.json()

                    # Log API response in debug mode for Method One calls
                    if em.method_one_retrieval:
                        logger.debug(
                            "[CONTEXT_BUILDER][METHOD1] API Response — %s",
                            json.dumps(data, default=str)[:2000],
                        )

                    chunks = data.get("chunks", [])
                    total = data.get("total_results", len(chunks))

                    # Extract ARC entity results (companion_summary + companion_data)
                    entities = data.get("entities", [])

                    # Extract Method One specific fields
                    llm_response = data.get("llm_response")
                    selected_sa = data.get("selected_sa")
                    sa_plan = data.get("sa_plan", [])

                    logger.info(
                        "[CONTEXT_BUILDER] '%s' returned %d chunk(s) (total_results=%d)",
                        source.name,
                        len(chunks),
                        total,
                    )

                    if logger.isEnabledFor(logging.DEBUG):
                        for _i, _chunk in enumerate(chunks):
                            _text = (
                                _chunk.get("chunk_text")
                                or _chunk.get("text")
                                or _chunk.get("content")
                                or ""
                            )
                            logger.debug(
                                "[CONTEXT_BUILDER] '%s' chunk[%d] score=%s id=%s text=%s",
                                source.name,
                                _i,
                                _chunk.get(
                                    "similarity_score", _chunk.get("score", "n/a")
                                ),
                                _chunk.get("chunk_id", _chunk.get("id", "n/a")),
                                _text[:500],
                            )
                        if llm_response:
                            logger.debug(
                                "[CONTEXT_BUILDER] '%s' llm_response=%s",
                                source.name,
                                llm_response[:1000],
                            )
                    else:
                        # Fallback: always log chunk summaries at INFO when DEBUG is unavailable
                        for _i, _chunk in enumerate(chunks):
                            _text = (
                                _chunk.get("chunk_text")
                                or _chunk.get("text")
                                or _chunk.get("content")
                                or ""
                            )
                            logger.info(
                                "[CONTEXT_BUILDER][CHUNK] '%s'[%d] ingestion_id=%s score=%s text=%s",
                                source.name,
                                _i,
                                _chunk.get("ingestion_id", "unknown"),
                                _chunk.get(
                                    "similarity_score", _chunk.get("score", "n/a")
                                ),
                                _text[:300],
                            )

                    # Log Method One specific data if present
                    if em.method_one_retrieval and sa_plan:
                        logger.info(
                            "[CONTEXT_BUILDER][METHOD1] '%s' selected_sa=%s, sa_plan_steps=%d",
                            source.name,
                            selected_sa,
                            len(sa_plan),
                        )

                    return RetrievedContext(
                        source_name=source.name,
                        classification_context=em.classification_context,
                        chunks=chunks if isinstance(chunks, list) else [],
                        total_results=total,
                        search_query=search_query,
                        requires_synthesis=source.requires_synthesis,
                        entities=entities if isinstance(entities, list) else [],
                        llm_response=llm_response,
                        selected_sa=selected_sa,
                        sa_plan=sa_plan if isinstance(sa_plan, list) else [],
                        method_one_retrieval=em.method_one_retrieval,
                    )

        except asyncio.TimeoutError:
            logger.error("[CONTEXT_BUILDER] Timeout retrieving from '%s'", source.name)
            return RetrievedContext(
                source_name=source.name,
                classification_context=em.classification_context,
                search_query=search_query,
                error="timeout",
            )
        except Exception as exc:
            logger.error(
                "[CONTEXT_BUILDER] Error retrieving from '%s': %s",
                source.name,
                exc,
                exc_info=True,
            )
            return RetrievedContext(
                source_name=source.name,
                classification_context=em.classification_context,
                search_query=search_query,
                error=str(exc),
            )

    # -- Phase-wise LLM synthesis --------------------------------------------

    async def _call_llm_for_synthesis(
        self,
        prompt: str,
        tenant_config: "TenantConfig",
    ) -> str:
        """Make a simple LLM call for phase synthesis."""
        try:
            url = f"{tenant_config.litellm_proxy_url}/chat/completions"

            # Use tenant's LiteLLM API key (same as mcp_connector)
            headers = {
                "Content-Type": "application/json",
            }
            api_key = tenant_config.litellm_api_key
            if api_key:
                headers["Authorization"] = f"Bearer {api_key}"
                logger.debug(
                    "[SYNTHESIS] Using API key: %s...",
                    api_key[:8] if len(api_key) > 8 else "***",
                )
            else:
                logger.warning("[SYNTHESIS] No litellm_api_key in tenant_config!")

            payload = {
                "model": os.getenv(
                    "SYNTHESIS_MODEL",
                    os.getenv("CHAT_MODEL", "bedrock-claude-sonnet-4-5"),
                ),
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.3,  # Lower temp for consistent output
                "max_tokens": 2000,
            }

            logger.debug("[SYNTHESIS] Calling %s with model %s", url, payload["model"])

            timeout = aiohttp.ClientTimeout(total=60)
            session = await self._get_aiohttp_session()
            async with session.post(url, json=payload, headers=headers) as resp:
                if resp.status != 200:
                    body = await resp.text()
                    logger.error(
                        "[SYNTHESIS] LLM call failed: %d - %s",
                        resp.status,
                        body[:200],
                    )
                    return ""
                data = await resp.json()
                return (
                    data.get("choices", [{}])[0].get("message", {}).get("content", "")
                )
        except Exception as exc:
            logger.error("[SYNTHESIS] LLM call error: %s", exc)
            return ""

    async def _synthesize_phase_with_llm(
        self,
        phase_name: str,
        steps: list[dict],
        min_steps: int,
        max_steps: int,
        tenant_config: "TenantConfig",
        chat_context_text: str | None = None,
        user_goal: str | None = None,
    ) -> list[dict]:
        """Use LLM to intelligently condense one phase's steps.

        When *user_goal* is provided the LLM adapts step names and descriptions
        to be specific to the user's transformation goal while preserving the
        Method1 phase/sub-phase structure (no wholesale replacement).
        When *chat_context_text* is also provided it is combined with the goal.
        """

        # Honour the caller-controlled cap (already sized for user's step request).
        min_steps = max(1, min_steps)

        # Build step list for this phase
        steps_text = "\n".join(
            [
                f"{i+1}. {s.get('stepName', 'Step')}: {s.get('stepDescription', '')[:150]}..."
                for i, s in enumerate(steps)
            ]
        )

        if user_goal and chat_context_text:
            prompt = f"""You are condensing a project phase into {min_steps}–{max_steps} high-level steps.

User's transformation goal: {user_goal}

Phase: {phase_name}
Original steps ({len(steps)} total):
{steps_text}

Uploaded Document Context (also consider this when adapting descriptions):
{chat_context_text[:1000]}

Instructions:
1. Group related steps into {min_steps}–{max_steps} high-level steps (NEVER exceed {max_steps})
2. PRESERVE the phase/sub-phase structure — do NOT invent new phases
3. Adapt step NAMES and DESCRIPTIONS to be specific and relevant to the user's goal above
   - Step names must reflect the actual technology/domain in the user's goal
   - Descriptions must explain how this phase activity applies to their specific transformation
4. Use clear, action-oriented step names (3-5 words)
5. Keep descriptions to 2 sentences max

Return ONLY a JSON array, no other text:
[
  {{"stepName": "Goal-specific Step Name", "description": "Two sentence description specific to the user's goal."}},
  ...
]"""
        elif user_goal:
            prompt = f"""You are condensing a project phase into {min_steps}–{max_steps} high-level steps.

User's transformation goal: {user_goal}

Phase: {phase_name}
Original steps ({len(steps)} total):
{steps_text}

Instructions:
1. Group related steps into {min_steps}–{max_steps} high-level steps (NEVER exceed {max_steps})
2. PRESERVE the phase/sub-phase structure — do NOT invent new phases
3. Adapt step NAMES and DESCRIPTIONS to be specific and relevant to the user's goal above
   - Step names must reflect the actual technology/domain in the user's goal
   - Descriptions must explain how this phase activity applies to their specific transformation
   - Example: if goal is "migrate angular to react", a Discovery step becomes "Angular Codebase Assessment"
4. Use clear, action-oriented step names (3-5 words)
5. Keep descriptions to 2 sentences max

Return ONLY a JSON array, no other text:
[
  {{"stepName": "Goal-specific Step Name", "description": "Two sentence description specific to the user's goal."}},
  ...
]"""
        elif chat_context_text:
            prompt = f"""You are condensing a project phase into {min_steps}–{max_steps} high-level steps, applying incremental changes based on an uploaded document.

Phase: {phase_name}
Original steps ({len(steps)} total):
{steps_text}

Uploaded Document Context (adapt step descriptions to reflect this — do NOT replace the plan wholesale):
{chat_context_text[:1500]}

Instructions:
1. Group related steps into {min_steps}–{max_steps} high-level steps (NEVER exceed {max_steps})
2. PRESERVE the overall step intent — apply INCREMENTAL changes only (enrich descriptions using the document)
3. Use clear, action-oriented step names (3-5 words)
4. Keep descriptions to 2 sentences max

Return ONLY a JSON array, no other text:
[
  {{"stepName": "Step Name Here", "description": "Two sentence description adapted from document."}},
  ...
]"""
        else:
            prompt = f"""You are condensing a project phase into {min_steps}–{max_steps} high-level steps following the 5-5-5 rule.

Phase: {phase_name}
Original steps ({len(steps)} total):
{steps_text}

Instructions:
1. Group related steps into {min_steps}–{max_steps} high-level steps (NEVER exceed {max_steps})
2. Each condensed step should represent a logical grouping of activities
3. Use clear, action-oriented step names (3-5 words)
4. Keep descriptions to 2 sentences max

Return ONLY a JSON array, no other text:
[
  {{"stepName": "Step Name Here", "description": "Two sentence description."}},
  ...
]"""
        response = await self._call_llm_for_synthesis(prompt, tenant_config)

        if not response:
            # Fallback: return first N steps if LLM fails
            logger.warning(
                "[SYNTHESIS] LLM failed for phase '%s', using fallback", phase_name
            )
            return [
                {
                    "stepName": s.get("stepName", ""),
                    "description": s.get("stepDescription", "")[:200],
                }
                for s in steps[:min_steps]
            ]

        # Parse JSON from response
        try:
            # Extract JSON array from response (may have markdown fences)
            json_match = re.search(r"\[[\s\S]*\]", response)
            if json_match:
                parsed = json.loads(json_match.group())
                if isinstance(parsed, list) and len(parsed) >= min_steps:
                    logger.info(
                        "[SYNTHESIS] Phase '%s': %d steps → %d condensed",
                        phase_name,
                        len(steps),
                        len(parsed),
                    )
                    return parsed[:max_steps]  # Cap at max
        except (json.JSONDecodeError, TypeError) as exc:
            logger.warning(
                "[SYNTHESIS] JSON parse failed for phase '%s': %s", phase_name, exc
            )

        # Fallback
        return [
            {
                "stepName": s.get("stepName", ""),
                "description": s.get("stepDescription", "")[:200],
            }
            for s in steps[:min_steps]
        ]

    def _generate_phase_description(self, phase_name: str) -> str:
        """Generate a meaningful description for a phase based on its name."""
        name = (phase_name or "").strip()
        if not name:
            return (
                "Execute this phase to advance the journey toward the target outcome."
            )

        lower = name.lower()
        if "discover" in lower or "assessment" in lower or "envision" in lower:
            return "Understand current state, constraints, and opportunities to define direction and priorities."
        if "strategy" in lower or "design" in lower:
            return "Define the target approach, architecture, and delivery strategy for execution."
        if "implement" in lower or "build" in lower or "transition" in lower:
            return "Execute the planned work, configure solutions, and transition capabilities into operation."
        if "run" in lower or "evolve" in lower or "optimi" in lower:
            return "Operate, monitor, and continuously improve outcomes for sustained value."
        return f"Deliver the objectives of {name} through coordinated activities and measurable outcomes."

    def _generate_subphase_description(
        self, subphase_name: str, phase_name: str = ""
    ) -> str:
        """Generate a meaningful description for a sub-phase based on its name and parent phase."""
        sub = (subphase_name or "").strip()
        phase = (phase_name or "").strip()
        if not sub:
            if phase:
                return f"Carry out focused activities within {phase} to progress the journey."
            return "Carry out focused activities to progress the journey."

        lower = sub.lower()
        if "discovery" in lower or "analysis" in lower or "assessment" in lower:
            return "Assess requirements, baseline conditions, and key constraints to inform planning."
        if "design" in lower or "blueprint" in lower or "architecture" in lower:
            return "Define solution patterns, structures, and decisions needed for delivery."
        if "quality" in lower or "test" in lower:
            return "Validate quality, performance, and readiness against expected standards."
        if "service" in lower or "operations" in lower or "support" in lower:
            return "Establish and run operational processes to ensure stable, reliable service outcomes."
        if "engagement" in lower or "governance" in lower or "management" in lower:
            return "Coordinate stakeholders, governance, and execution to keep delivery aligned."
        if phase:
            return f"Execute {sub} activities within {phase} to advance this part of the journey."
        return f"Execute {sub} activities to advance this part of the journey."

    async def _synthesize_sa_plan_phasewise(
        self,
        sa_plan: list[dict],
        selected_sa: str,
        tenant_config: "TenantConfig",
        messages: list | None = None,
    ) -> list[dict]:
        """Synthesize full journey by processing each phase → methodGroup (subphase) with LLM.

        When *messages* is provided two extra signals are extracted:
        1. Uploaded document text from [CHAT DOCUMENTS CONTEXT] blocks — step descriptions
           are enriched incrementally rather than copied verbatim.
        2. An explicit step count from the user's message (e.g. "3 steps") — the
           per-subphase cap is adjusted so the total honours the user's request.
        """

        # ── Extract user intent from conversation ─────────────────────────────────
        _chat_doc_text: str = self._extract_chat_doc_text(messages) if messages else ""
        _requested_step_count: int | None = (
            self._extract_requested_step_count(messages) if messages else None
        )
        # Extract the user's primary goal from the latest user message so the
        # synthesis LLM can adapt step names/descriptions to be specific to it
        # while preserving the Method1 phase/sub-phase structure.
        _user_goal: str = ""
        if messages:
            for _msg in reversed(messages):
                if _msg.role != "user":
                    continue
                _raw = _msg.content if isinstance(_msg.content, str) else ""
                if not _raw and hasattr(_msg, "text_content"):
                    _raw = _msg.text_content or ""
                _raw = self.clean_chat_context_from_content(_raw)
                _raw = self.clean_project_context_from_content(_raw)
                _raw = _raw.strip()
                if _raw:
                    _user_goal = _raw[:500]
                    break
        if _chat_doc_text:
            logger.info(
                "[SYNTHESIS] Uploaded document detected (%d chars) — will apply incremental changes",
                len(_chat_doc_text),
            )
        if _requested_step_count:
            logger.info(
                "[SYNTHESIS] User requested %d total steps — will target this count",
                _requested_step_count,
            )
        if _user_goal:
            logger.info(
                "[SYNTHESIS] User goal extracted for context-aware synthesis: %s",
                _user_goal[:120],
            )

        # ── Journey size limits: max 20 total steps ───────────────────────────────
        # 5 phases × 3 subphases × 2 steps = 30 theoretical max
        # Typical 3-phase journey: 3 × 3 × 2 = 18 steps
        MAX_PHASES = 5
        MAX_SUBPHASES_PER_PHASE = 3
        MAX_STEPS_PER_SUBPHASE = (
            2  # default cap per sub-phase (may be overridden below)
        )

        # Group by phase, then by methodGroup within each phase
        phase_groups: dict[str, dict[str, list[dict]]] = {}
        phase_order: list[str] = []
        for step in sa_plan:
            phase = step.get("phase", "Unknown Phase")
            method_group = (
                step.get("methodGroup") or step.get("method_group") or "General"
            )
            if phase not in phase_groups:
                phase_groups[phase] = {}
                phase_order.append(phase)
            if method_group not in phase_groups[phase]:
                phase_groups[phase][method_group] = []
            phase_groups[phase][method_group].append(step)

        # ── Enforce max 5 phases by merging the smallest tail phases ───────
        if len(phase_order) > MAX_PHASES:
            logger.info(
                "[SYNTHESIS] %d phases exceed limit of %d — merging tail phases",
                len(phase_order),
                MAX_PHASES,
            )
            kept = phase_order[: MAX_PHASES - 1]
            merged_name = phase_order[MAX_PHASES - 1]  # merge INTO the last kept
            for extra_phase in phase_order[MAX_PHASES - 1 :]:
                if extra_phase == merged_name:
                    continue
                for mg, steps in phase_groups[extra_phase].items():
                    phase_groups.setdefault(merged_name, {}).setdefault(mg, []).extend(
                        steps
                    )
                del phase_groups[extra_phase]
            phase_order = kept + [merged_name]

        # ── Enforce max 5 subphases per phase by merging smallest groups ───
        for phase_name in phase_order:
            subphases = phase_groups[phase_name]
            if len(subphases) <= MAX_SUBPHASES_PER_PHASE:
                continue
            # Sort sub-phases by step count ascending; merge the smallest into
            # the nearest larger group until we are at the limit.
            sorted_sps = sorted(subphases.keys(), key=lambda k: len(subphases[k]))
            while len(subphases) > MAX_SUBPHASES_PER_PHASE:
                smallest = sorted_sps.pop(0)
                # Merge into the next-smallest remaining group
                target = sorted_sps[0]
                logger.info(
                    "[SYNTHESIS] Phase '%s': merging SubPhase '%s' (%d steps) into '%s'",
                    phase_name,
                    smallest,
                    len(subphases[smallest]),
                    target,
                )
                subphases[target].extend(subphases.pop(smallest))

        total_steps = sum(
            len(steps) for sub in phase_groups.values() for steps in sub.values()
        )
        logger.info(
            "[SYNTHESIS] Starting phase-wise synthesis: %d phases, %d total steps",
            len(phase_groups),
            total_steps,
        )

        # Build a flat list of (phase_name, method_group, steps, min, max) work items
        # preserving phase/subphase order so we can re-sequence step numbers afterwards.
        WorkItem = tuple  # (phase_name, method_group, steps, min_steps, max_steps)
        work_items: list[WorkItem] = []
        for phase_name in phase_order:
            for method_group, steps in phase_groups[phase_name].items():
                # Target 1–2 condensed steps per sub-phase to keep total ≤20
                min_steps, max_steps = 1, MAX_STEPS_PER_SUBPHASE
                work_items.append(
                    (phase_name, method_group, steps, min_steps, max_steps)
                )

        # ── If user requested a specific step count, recompute per-subphase cap ──
        if _requested_step_count and work_items:
            _steps_per_subphase = max(1, _requested_step_count // len(work_items))
            work_items = [
                (pn, mg, steps, 1, _steps_per_subphase)
                for pn, mg, steps, _min, _max in work_items
            ]
            logger.info(
                "[SYNTHESIS] Adjusted per-subphase cap=%d to target %d steps across %d subphases",
                _steps_per_subphase,
                _requested_step_count,
                len(work_items),
            )

        # --- Decide which subphases need LLM and which can be passed through ---
        # Skip LLM when the subphase already has ≤ min_steps (no condensation possible/needed).
        llm_indices: list[int] = []
        passthrough_results: dict[int, list[dict]] = {}

        for idx, (phase_name, method_group, steps, min_steps, _max_steps) in enumerate(
            work_items
        ):
            if len(steps) <= min_steps:
                # Already compact — map directly without an LLM call
                passthrough_results[idx] = [
                    {
                        "stepName": s.get("stepName", f"Step {idx}"),
                        "description": s.get("stepDescription", "")[:200],
                    }
                    for s in steps
                ]
                logger.info(
                    "[SYNTHESIS] Phase '%s' / SubPhase '%s': %d step(s) — skipping LLM (already compact)",
                    phase_name,
                    method_group,
                    len(steps),
                )
            else:
                llm_indices.append(idx)
                logger.info(
                    "[SYNTHESIS] Phase '%s' / SubPhase '%s': %d steps → target %d-%d (LLM)",
                    phase_name,
                    method_group,
                    len(steps),
                    min_steps,
                    _max_steps,
                )

        # --- Run all LLM-needed subphases IN PARALLEL ---
        if llm_indices:
            logger.info(
                "[SYNTHESIS] Running %d LLM calls in parallel", len(llm_indices)
            )
            llm_tasks = [
                self._synthesize_phase_with_llm(
                    f"{work_items[i][0]} / {work_items[i][1]}",
                    work_items[i][2],
                    work_items[i][3],
                    work_items[i][4],
                    tenant_config,
                    chat_context_text=_chat_doc_text or None,
                    user_goal=_user_goal or None,
                )
                for i in llm_indices
            ]
            llm_results = await asyncio.gather(*llm_tasks)
            llm_result_map: dict[int, list[dict]] = dict(zip(llm_indices, llm_results))
        else:
            llm_result_map = {}

        # --- Reassemble in original order, assign sequential step numbers ---
        condensed_journey: list[dict] = []
        step_num = 0
        # Track subphase names already used across ALL phases so that the same
        # subphase label cannot appear under two different phases.
        seen_subphases: set[str] = set()
        # Track all step names ever used globally to ensure no cross-phase duplicate step names
        seen_step_names_global: set[str] = set()
        # Track step names already used within each (phase, subphase) bucket to
        # ensure step names are unique within a subphase.
        seen_step_names_per_subphase: dict[str, set[str]] = {}
        for idx, (phase_name, method_group, _steps, _min, _max) in enumerate(
            work_items
        ):
            subphase_condensed = passthrough_results.get(idx) or llm_result_map.get(
                idx, []
            )
            # Sub-phase name must not duplicate the parent phase name.
            # Strip common prefixes like "Phase N: " before comparing so that
            # "Phase 1: Discover & Envision" vs "Discover & Envision" also match.
            # When a duplicate is detected, use the step name instead of a
            # blanket "General Activities" so every step gets a meaningful SubPhase.
            _phase_bare = phase_name.strip()
            _phase_core = re.sub(
                r"^phase\s*\d+[:\-–]?\s*", "", _phase_bare, flags=re.IGNORECASE
            ).strip()
            _mg_core = re.sub(
                r"^phase\s*\d+[:\-–]?\s*", "", method_group, flags=re.IGNORECASE
            ).strip()
            subphase_is_dup_of_phase = (
                _mg_core.lower() == _phase_core.lower()
                or method_group.strip().lower() == _phase_bare.lower()
            )
            # Also treat as duplicate when the same subphase name was already
            # used under a different phase (subphase names must be unique across phases).
            _mg_norm = method_group.strip().lower()
            subphase_already_used = (
                not subphase_is_dup_of_phase and _mg_norm in seen_subphases
            )

            resolved_method_group = method_group

            if subphase_is_dup_of_phase or subphase_already_used:
                # Instead of using step names as the subphase (which shatters groups),
                # generate a unique semantic subphase name!
                _phase_label = _phase_core or _phase_bare
                alternatives = [
                    f"{_phase_label} Execution",
                    f"{_phase_label} Operations",
                    f"{_phase_label} Activities",
                    f"Manage {_phase_label}",
                    f"Execute {_phase_label}",
                ]
                resolved = False
                for alt in alternatives:
                    if alt.lower() not in seen_subphases:
                        resolved_method_group = alt
                        resolved = True
                        break

                if not resolved:
                    _fallback_suffixes = [
                        "Processes",
                        "Procedures",
                        "Initiatives",
                        "Actions",
                        "Workflows",
                    ]
                    _fallback_idx = 0
                    while True:
                        suffix = _fallback_suffixes[
                            _fallback_idx % len(_fallback_suffixes)
                        ]
                        alt = f"{_phase_label} {suffix}"
                        if _fallback_idx >= len(_fallback_suffixes):
                            alt = f"{alt} {_fallback_idx}"
                        if alt.lower() not in seen_subphases:
                            resolved_method_group = alt
                            break
                        _fallback_idx += 1

                logger.info(
                    "[SYNTHESIS] SubPhase '%s' replaced with '%s' to avoid duplication",
                    method_group,
                    resolved_method_group,
                )
                seen_subphases.add(resolved_method_group.lower())
            else:
                seen_subphases.add(_mg_norm)

            for step in subphase_condensed:
                step_num += 1
                step_name = step.get("stepName", f"Step {step_num}")
                # Strip trailing standalone numbers from the step name to identify pseudo-duplicates
                step_name = re.sub(r"\s+\d+$", "", str(step_name).strip())

                resolved_subphase = resolved_method_group

                # Deduplicate step names globally and within the same bucket
                subphase_key = f"{phase_name}::{resolved_subphase}"
                if subphase_key not in seen_step_names_per_subphase:
                    seen_step_names_per_subphase[subphase_key] = set()

                base_name = step_name
                is_duplicate = (
                    step_name.lower() in seen_step_names_global
                    or step_name.lower() in seen_step_names_per_subphase[subphase_key]
                )

                if is_duplicate:
                    _sp_label = (
                        re.sub(
                            r"^phase\s*\d+[:\-\u2013]?\s*",
                            "",
                            resolved_subphase,
                            flags=re.IGNORECASE,
                        ).strip()
                        or resolved_subphase.strip()
                    )

                    alternatives = [
                        f"Execute {_sp_label}",
                        f"Perform {_sp_label}",
                        f"Complete {_sp_label}",
                        f"Manage {_sp_label}",
                        f"Review {_sp_label}",
                        f"Finalize {_sp_label}",
                        f"Implement {_sp_label}",
                        f"Validate {_sp_label}",
                        f"Prepare {_sp_label}",
                        f"Assess {_sp_label}",
                    ]

                    resolved_step = False
                    for alt in alternatives:
                        first_word = alt.split(" ")[0].lower()
                        if first_word in _sp_label.lower():
                            continue

                        if (
                            alt.lower() not in seen_step_names_global
                            and alt.lower()
                            not in seen_step_names_per_subphase[subphase_key]
                        ):
                            step_name = alt
                            resolved_step = True
                            break

                    if not resolved_step:
                        _fallback_suffixes = [
                            "Process",
                            "Procedure",
                            "Action",
                            "Routine",
                            "Operation",
                            "Initiative",
                        ]
                        _fallback_idx = 0
                        while True:
                            suffix = _fallback_suffixes[
                                _fallback_idx % len(_fallback_suffixes)
                            ]
                            alt = f"{_sp_label} {suffix}"
                            if _fallback_idx >= len(_fallback_suffixes):
                                alt = f"{alt} {_fallback_idx}"
                            if (
                                alt.lower() not in seen_step_names_global
                                and alt.lower()
                                not in seen_step_names_per_subphase[subphase_key]
                            ):
                                step_name = alt
                                break
                            _fallback_idx += 1

                    logger.info(
                        "[SYNTHESIS] Duplicate step name '%s' in SubPhase '%s' — renamed to '%s'",
                        base_name,
                        resolved_subphase,
                        step_name,
                    )

                seen_step_names_per_subphase[subphase_key].add(step_name.lower())
                seen_step_names_global.add(step_name.lower())

                # Generate phase and subphase descriptions since Method1 sa_plan doesn't include them
                phase_description = self._generate_phase_description(phase_name)
                subphase_description = self._generate_subphase_description(
                    resolved_subphase, phase_name
                )

                condensed_journey.append(
                    {
                        "Step No.": f"Step: {step_num}",
                        "Phase": phase_name,
                        "PhaseDescription": phase_description,
                        "SubPhase": resolved_subphase,
                        "SubPhaseDescription": subphase_description,
                        "Step Name": step_name,
                        "Description": step.get("description", ""),
                        "Pre-Requisite": (
                            f"Step: {step_num - 1}" if step_num > 1 else None
                        ),
                    }
                )

        # ── Trim to user-requested total when specified ─────────────────────────
        # The per-subphase distribution may still yield more steps than the user
        # asked for (e.g. 3 subphases × 1 step when user asked for 2).  Trim from
        # the tail so the most important phases appear first, then re-sequence.
        if _requested_step_count and len(condensed_journey) > _requested_step_count:
            condensed_journey = condensed_journey[:_requested_step_count]
            for i, s in enumerate(condensed_journey, 1):
                s["Step No."] = f"Step: {i}"
                s["Pre-Requisite"] = f"Step: {i - 1}" if i > 1 else None
            logger.info(
                "[SYNTHESIS] Trimmed condensed journey to %d steps per user request",
                _requested_step_count,
            )

        logger.info(
            "[SYNTHESIS] Completed: %d total condensed steps from %d phases (%d LLM calls, %d passthrough)",
            len(condensed_journey),
            len(phase_groups),
            len(llm_indices),
            len(passthrough_results),
        )

        return condensed_journey

    # -- formatting ----------------------------------------------------------

    async def _format_context(
        self,
        results: list[RetrievedContext],
        tenant_config: "TenantConfig" = None,
        phase: JourneyPhase | None = None,
        messages: list | None = None,
    ) -> tuple[str, list[dict]]:
        """Format retrieved chunks into a context block for LLM injection.

        Returns:
            Tuple of (formatted_context_string, condensed_sa_plan_steps).
            condensed_sa_plan_steps is non-empty only for Method One plans.
        """
        parts: list[str] = ["[ENTERPRISE MEMORY CONTEXT START]"]
        _condensed_sa_plan: list[dict] = []

        char_budget = self._config.max_context_chars
        chars_used = 0

        for result in results:
            if chars_used >= char_budget:
                break

            source_header = (
                f"\n--- Source: {result.source_name} "
                f"(collection: {result.classification_context}) ---"
            )
            parts.append(source_header)
            chars_used += len(source_header)

            # For Method One retrieval, use PHASE-WISE LLM SYNTHESIS
            # Each phase is processed separately by LLM to condense intelligently
            if result.method_one_retrieval:
                if not result.sa_plan:
                    logger.warning(
                        "[CONTEXT_BUILDER] Method One source '%s' has no sa_plan - skipping",
                        result.source_name,
                    )
                    parts.append(f"--- End Source: {result.source_name} ---")
                    continue

                # Use phase-wise LLM synthesis if tenant_config is available
                if tenant_config:
                    condensed_steps = await self._synthesize_sa_plan_phasewise(
                        result.sa_plan,
                        result.selected_sa or "Standard Approach",
                        tenant_config,
                        messages=messages,
                    )
                else:
                    # Fallback: simple extraction without LLM
                    logger.warning(
                        "[CONTEXT_BUILDER] No tenant_config, using simple extraction"
                    )
                    condensed_steps = []
                    step_num = 0
                    _fb_phase_groups: dict[str, dict[str, list[dict]]] = {}
                    _fb_phase_order: list[str] = []
                    for _fb_step in result.sa_plan:
                        _fb_phase = _fb_step.get("phase", "Unknown Phase")
                        _fb_mg = (
                            _fb_step.get("methodGroup")
                            or _fb_step.get("method_group")
                            or "General"
                        )
                        if _fb_phase not in _fb_phase_groups:
                            _fb_phase_groups[_fb_phase] = {}
                            _fb_phase_order.append(_fb_phase)
                        if _fb_mg not in _fb_phase_groups[_fb_phase]:
                            _fb_phase_groups[_fb_phase][_fb_mg] = []
                        _fb_phase_groups[_fb_phase][_fb_mg].append(_fb_step)

                    # Enforce 5-5-5: cap phases, subphases, steps
                    _fb_phase_order = _fb_phase_order[:5]
                    for _fb_pname in _fb_phase_order:
                        _fb_mg_keys = list(_fb_phase_groups[_fb_pname].keys())[:5]
                        for _fb_mg_name in _fb_mg_keys:
                            _fb_steps = _fb_phase_groups[_fb_pname][_fb_mg_name]
                            for step in _fb_steps[:5]:  # Fallback: first 5 per subphase
                                step_num += 1
                                condensed_steps.append(
                                    {
                                        "Step No.": f"Step: {step_num}",
                                        "Phase": _fb_pname,
                                        "PhaseDescription": self._generate_phase_description(
                                            _fb_pname
                                        ),
                                        "SubPhase": _fb_mg_name,
                                        "SubPhaseDescription": self._generate_subphase_description(
                                            _fb_mg_name, _fb_pname
                                        ),
                                        "Step Name": step.get("stepName", ""),
                                        "Description": step.get("stepDescription", "")[
                                            :200
                                        ],
                                        "Pre-Requisite": (
                                            f"Step: {step_num - 1}"
                                            if step_num > 1
                                            else None
                                        ),
                                    }
                                )

                # Build the pre-made plan injection
                import json as _json

                sa_name = result.selected_sa or "Standard Approach"

                _is_refinement = phase == JourneyPhase.REFINED_JOURNEY
                _chat_doc_text_fmt = (
                    self._extract_chat_doc_text(messages) if messages else ""
                )
                # Extract user goal so the ADAPTED branch fires whenever the user
                # has a specific intent (not just when a document was uploaded).
                _user_goal_fmt: str = ""
                if messages:
                    for _gm in reversed(messages):
                        if _gm.role != "user":
                            continue
                        _gr = _gm.content if isinstance(_gm.content, str) else ""
                        if not _gr and hasattr(_gm, "text_content"):
                            _gr = _gm.text_content or ""
                        _gr = self.clean_chat_context_from_content(_gr)
                        _gr = self.clean_project_context_from_content(_gr)
                        _gr = _gr.strip()
                        if _gr:
                            _user_goal_fmt = _gr[:300]
                            break

                if _is_refinement:
                    pre_made_plan = f"""
[METHOD ONE REFERENCE PLAN - PRESERVE STRUCTURE]

Standard Approach: {sa_name}

⛔ MANDATORY — PLAN PRESERVATION RULES:
- You MUST keep ALL existing phases, step names, step count, and step order EXACTLY.
- Do NOT remove, reorder, rename, collapse, or split any existing phases or steps.
- Do NOT change step names to include user-specific details (client names, tool names).
- ONLY ENRICH existing step DESCRIPTIONS by incorporating the user's context-gathering
  and step-refining answers (industry, constraints, objectives, etc.).
- You MAY ADD new steps ONLY if the user explicitly requests them. Insert at the end
  of the appropriate phase.
- The step count in your refined ```json block MUST equal the original count below
  (plus any explicitly user-requested additions).
- Emit the EXECUTION_PAYLOAD JSON with the same structure as the ONLY representation
  of the refined plan. DO NOT re-print the phase/sub-phase/step hierarchy as markdown
  in chat.

"""
                elif _chat_doc_text_fmt or _user_goal_fmt:
                    _goal_section = (
                        f"\nUser's transformation goal: {_user_goal_fmt}\n"
                        if _user_goal_fmt
                        else ""
                    )
                    _doc_note = (
                        "\n(An uploaded document is also available in context — use it to further enrich step descriptions.)\n"
                        if _chat_doc_text_fmt
                        else ""
                    )
                    pre_made_plan = f"""
[PRE-SYNTHESIZED PLAN - USE THIS EXACTLY]

Standard Approach: {sa_name}
{_goal_section}
⛔ MANDATORY INSTRUCTION — DO NOT IGNORE:
This plan has ALREADY been adapted to the user's goal and context by the backend.
You MUST copy the JSON Block below exactly into your Turn 1 response.
Do NOT generate your own plan. Do NOT rename, summarise, condense, or rewrite it.
Do NOT call any MCP tools. The plan is already complete and domain-specific.{_doc_note}
Steps to follow:
1. Write your welcome greeting (1-2 sentences)
2. Copy the JSON Block below EXACTLY (the ```json [...] ``` block) — this is the
   ONLY representation of the plan you must emit. DO NOT also print the phase/
   sub-phase/step hierarchy as markdown in chat.
3. Ask Context Question 1

"""
                else:
                    pre_made_plan = f"""
[PRE-SYNTHESIZED PLAN - USE THIS EXACTLY]

Standard Approach: {sa_name}

⛔ MANDATORY INSTRUCTION — DO NOT IGNORE:
You MUST copy the JSON Block below exactly into your Turn 1 response.
Do NOT generate your own plan. Do NOT summarise, condense, or rewrite it.
Do NOT call any MCP tools. The plan is already complete.

Steps to follow:
1. Write your welcome greeting (1-2 sentences)
2. Copy the JSON Block below EXACTLY (the ```json [...] ``` block) — this is the
   ONLY representation of the plan you must emit. DO NOT also print the phase/
   sub-phase/step hierarchy as markdown in chat.
3. Ask Context Question 1

"""
                # Build JSON representation
                if _is_refinement:
                    pre_made_plan += f"""

**Reference JSON (preserve step names, phases, and step count — enrich descriptions ONLY):**

```json
{_json.dumps(condensed_steps, indent=2)}
```

[END METHOD ONE REFERENCE PLAN]
"""
                elif _chat_doc_text_fmt or _user_goal_fmt:
                    pre_made_plan += f"""

**JSON Block to Output (copy exactly):**

```json
{_json.dumps(condensed_steps, indent=2)}
```

[END PRE-SYNTHESIZED PLAN]
"""
                else:
                    pre_made_plan += f"""

**JSON Block to Output (copy exactly):**

```json
{_json.dumps(condensed_steps, indent=2)}
```

[END PRE-SYNTHESIZED PLAN]
"""
                parts.append(pre_made_plan)
                chars_used += len(pre_made_plan)

                _condensed_sa_plan = condensed_steps
                logger.info(
                    "[CONTEXT_BUILDER][METHOD1] Phase-wise synthesized %d condensed steps",
                    len(condensed_steps),
                )
            else:
                # Fallback to chunks for non-Method One sources
                sorted_chunks = sorted(
                    result.chunks,
                    key=lambda c: (
                        float(c.get("cosine_similarity", 0))
                        if isinstance(c, dict)
                        else 0
                    ),
                    reverse=True,
                )

                for ci, chunk in enumerate(sorted_chunks):
                    if chars_used >= char_budget:
                        parts.append("... [context truncated due to size limit]")
                        logger.warning(
                            "[CONTEXT_BUILDER][FORMAT] Budget exhausted at chunk %d/%d",
                            ci,
                            len(sorted_chunks),
                        )
                        break

                    if not isinstance(chunk, dict):
                        continue

                    text = (
                        chunk.get("chunk_text")
                        or chunk.get("text")
                        or chunk.get("content")
                        or ""
                    )
                    if not text:
                        continue

                    similarity = chunk.get("similarity_percentage", "")
                    source_file = chunk.get("file_name", "")
                    source_id = chunk.get("source_id", "")

                    meta_parts: list[str] = []
                    if source_file:
                        meta_parts.append(f"file: {source_file}")
                    if source_id:
                        meta_parts.append(f"source: {source_id}")
                    if similarity:
                        meta_parts.append(f"similarity: {similarity}%")
                    meta_line = f"  [{', '.join(meta_parts)}]" if meta_parts else ""

                    chunk_block = f"{meta_line}\n{text.strip()}\n"

                    remaining = char_budget - chars_used
                    if len(chunk_block) > remaining:
                        chunk_block = (
                            chunk_block[:remaining] + "\n... [chunk truncated]"
                        )

                    parts.append(chunk_block)
                    chars_used += len(chunk_block)

            parts.append(f"--- End Source: {result.source_name} ---")

        parts.append("\n[ENTERPRISE MEMORY CONTEXT END]")

        # NOTE: Removed separate journey_synthesizer prompt injection.
        # The journey_builder.md skill already handles plan generation correctly.
        # Adding a separate synthesizer prompt was causing LLM confusion.

        formatted = "\n".join(parts)
        logger.info(
            "[CONTEXT_BUILDER][FORMAT] Final context block — %d total chars",
            len(formatted),
        )

        return formatted, _condensed_sa_plan


# ---------------------------------------------------------------------------
# Singleton access
# ---------------------------------------------------------------------------

_instance: ContextBuilderService | None = None


def get_context_builder_service() -> ContextBuilderService:
    """Get or create the singleton ContextBuilderService instance."""
    global _instance
    if _instance is None:
        _instance = ContextBuilderService()
    return _instance
