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
import uuid
from pathlib import Path
from typing import TYPE_CHECKING, Optional

import aiohttp

from models.context_builder import (
    AskModeResult,
    ContextBuilderConfig,
    ContextBuildResult,
    ContextSourceConfig,
    JourneyPhase,
    RetrievalStrategy,
    RetrievedContext,
)

if TYPE_CHECKING:
    from models.chat_completion import ChatMessage
    from models.planning import Workflow
    from models.tenant_config import TenantConfig

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Config loading
# ---------------------------------------------------------------------------

_ENV_VAR_PATTERN = re.compile(r"\$\{(\w+)\}")


def _interpolate_env_vars(raw: str) -> str:
    """Replace ``${VAR_NAME}`` placeholders with environment variable values."""

    def _replacer(match: re.Match) -> str:
        var = match.group(1)
        return os.getenv(var, match.group(0))

    return _ENV_VAR_PATTERN.sub(_replacer, raw)


def load_context_builder_config() -> ContextBuilderConfig:
    """Load and validate the Context Builder configuration.

    Resolution order:
      1. ``CONTEXT_BUILDER_CONFIG_PATH`` env var (absolute or relative to cwd).
      2. ``config/context_builder_config.json`` relative to the project root.

    Environment variable placeholders (``${VAR}``) in string values are
    interpolated before JSON parsing.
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
        "[CONTEXT_BUILDER] Config loaded — enabled=%s, strategy=%s, sources=%d",
        config.enabled,
        config.retrieval_strategy.value,
        len(config.context_sources),
    )
    return config


# ---------------------------------------------------------------------------
# Journey phase detection
# ---------------------------------------------------------------------------


def detect_journey_phase(
    *,
    replan_mode: bool,
    workflow: Optional[Workflow] = None,
    messages: list[ChatMessage] | None = None,
) -> JourneyPhase:
    """Determine the current journey phase from pre-LLM-call signals.

    The phase dictates whether the Context Builder fires and which
    Enterprise Memory sources are queried.

    Decision tree (evaluated top-to-bottom, first match wins):
      1. ``replan_mode`` is True → REPLAN
      2. No plan exists yet (workflow is None or workflow.plan is None) → INDICATIVE_JOURNEY
      3. Workflow has a plan → REFINED_JOURNEY (so METHOD ONE REFERENCE PLAN is injected)
      4. Last assistant message contains a context-gathering form → CONTEXT_GATHERING
      5. Otherwise (no plan yet, but context gathering in progress) → CONTEXT_GATHERING

    NOTE: REFINED_JOURNEY is checked BEFORE context-gathering form detection.
    This ensures that once a plan exists, the [METHOD ONE REFERENCE PLAN]
    context is always injected on subsequent turns, preserving the original step count.
    """
    if replan_mode:
        return JourneyPhase.REPLAN

    # No plan yet — this is an indicative (first-planning) turn regardless of
    # how many conversational messages have already been exchanged.
    if workflow is None or workflow.plan is None:
        return JourneyPhase.INDICATIVE_JOURNEY

    # If workflow has a plan, we're refining it — inject the METHOD ONE REFERENCE PLAN
    # This MUST be checked before context-gathering form detection to ensure the
    # original plan structure is preserved and injected on every subsequent turn.
    if workflow.plan is not None:
        return JourneyPhase.REFINED_JOURNEY

    # Check if assistant is asking context-gathering questions (no plan yet)
    if messages:
        last_assistant = _get_last_assistant_content(messages)
        if last_assistant and _has_context_gathering_form(last_assistant):
            return JourneyPhase.CONTEXT_GATHERING

    # No plan yet — must be mid-context-gathering
    return JourneyPhase.CONTEXT_GATHERING


def _get_last_assistant_content(messages: list[ChatMessage]) -> str | None:
    """Return the text content of the most recent assistant message."""
    for msg in reversed(messages):
        if msg.role == "assistant" and msg.content:
            if isinstance(msg.content, str):
                return msg.content
            if isinstance(msg.content, list):
                return " ".join(
                    block.get("text", "")
                    for block in msg.content
                    if isinstance(block, dict)
                )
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

    def __init__(self, config: ContextBuilderConfig | None = None):
        self._config = config or load_context_builder_config()

    @property
    def config(self) -> ContextBuilderConfig:
        return self._config

    def reload_config(self) -> None:
        """Hot-reload configuration from disk."""
        self._config = load_context_builder_config()

    # -- gate ----------------------------------------------------------------

    def should_retrieve(self, phase: JourneyPhase) -> bool:
        """Return True if retrieval is enabled globally AND for this phase."""
        if not self._config.enabled:
            return False
        if not os.getenv("CONTEXT_BUILDER_ENABLED", "true").lower() == "true":
            return False
        return self._config.retrieval_triggers.is_active(phase)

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
        )
        return result.formatted_context

    async def _is_technical_query(self, query: str, tenant_config: Optional["TenantConfig"] = None) -> bool:
        """Use an LLM call to determine if a query is a technical/transformation-focused
        request that warrants Enterprise Memory retrieval, or a generic/meta question
        (greeting, capability inquiry, small talk) that should skip Method1.

        Falls back to True (allow retrieval) if no tenant_config is available.
        """
        if not tenant_config:
            logger.debug(
                "[CONTEXT_BUILDER] No tenant_config for query classification — defaulting to TECHNICAL"
            )
            return True

        prompt = """You are a query classifier for an enterprise business transformation and software engineering planning assistant.

Classify the user query below as either TECHNICAL or GENERIC.

TECHNICAL: The user is describing a real business, technology, or software engineering goal. This includes:
  Enterprise transformation goals:
  - "migrate our SAP ERP to S/4HANA"
  - "move our on-prem infrastructure to AWS"
  - "develop a transformation strategy with an integrated roadmap across technology, operations, and business"
  - "implement a PLM system for our manufacturing division"
  - "digitise our finance processes"
  - "build a cloud-first strategy for our enterprise"
  - "we need a roadmap for our digital transformation"
  - "help us modernise our supply chain operations"
  Code migration goals (source code between languages or frameworks):
  - "migrate this Java Spring Boot app to Python FastAPI"
  - "port our Node.js service to Go"
  - "convert this Angular project to React"
  Green field implementation goals (build new software from scratch):
  - "build me a REST API in Python"
  - "create a complete microservices backend for order processing"
  - "generate a full-stack web app with React and Node.js"
  - "scaffold a new Go service from scratch"
  Enhancements and evolution goals (modify or improve existing code):
  - "add TypeScript support to our React app"
  - "implement authentication in this API"
  - "refactor this codebase for better performance"
  - "add unit tests to this module"
  The query expresses intent to plan, build, transform, migrate, implement, or generate something — as long as a real actionable goal is present.

GENERIC: The query contains no actionable goal whatsoever. This is strictly limited to:
  - Pure greetings / small talk: "Hi", "Hello", "How are you?", "Good morning"
  - Pure capability or offer questions: "Can you help me?", "What can you do?", "Do you support X?", "Can you assist with migration tasks?"
  - Pure identity or meta questions: "Who are you?", "What is this tool?", "What are your capabilities?"
  - Acknowledgements / filler: "Okay", "Got it", "Thanks", "Sure"

When in doubt, classify as GENERIC. If the goal is unclear or could be interpreted either way, prefer GENERIC so the assistant can ask the user to rephrase with more detail.

User query: \"{query}\"

Respond with ONLY one word — TECHNICAL or GENERIC. No explanation."""

        response = await self._call_llm_for_synthesis(
            prompt.format(query=query[:300]), tenant_config
        )

        classification = response.strip().upper()
        is_technical = classification.startswith("TECHNICAL")
        logger.info(
            "[CONTEXT_BUILDER] Query classification → %s | query: %s",
            classification,
            query[:120],
        )
        return is_technical

    async def _matches_method1_capabilities(
        self, query: str, tenant_config: Optional["TenantConfig"] = None
    ) -> bool:
        """Check if query matches Method1 capabilities before making the retrieval call.

        This prevents unnecessary Method1 API calls for queries outside its scope.
        Returns True if query aligns with Method1 capabilities, False otherwise.
        """
        if not tenant_config:
            logger.debug(
                "[CONTEXT_BUILDER] No tenant_config — skipping capability check, defaulting to True"
            )
            return True

        # Get capabilities from config
        capabilities = self._config.method1_capabilities
        if not capabilities or not capabilities.get("enabled", False):
            logger.debug("[CONTEXT_BUILDER] Method1 capability check disabled")
            return True

        capability_list = capabilities.get("capabilities", [])
        if not capability_list:
            logger.debug("[CONTEXT_BUILDER] No capabilities defined in config")
            return True

        capabilities_str = "\n".join([f"- {cap}" for cap in capability_list])

        prompt = f"""You are a capability matcher for an enterprise transformation service.

Below is a list of topics Method1 can handle:

{capabilities_str}

User query: "{query}"

Determine if the user's query is related to ANY of the capabilities above.

Respond with ONLY one word: MATCH or NO_MATCH
- MATCH: Query is related to one or more listed capabilities
- NO_MATCH: Query is outside the scope of listed capabilities"""

        response = await self._call_llm_for_synthesis(prompt, tenant_config)

        result = response.strip().upper()
        is_match = result.startswith("MATCH")

        logger.info(
            "[CONTEXT_BUILDER] Method1 capability check → %s | query: %s",
            result,
            query[:120],
        )
        return is_match

    async def _matches_gen_wizard_proxy_capabilities(
        self, query: str, tenant_config: Optional["TenantConfig"] = None
    ) -> bool:
        """Check if query matches GenWizardProxy capabilities before routing to the static source.

        Returns True if query aligns with GenWizardProxy capabilities (code/tech tasks),
        False otherwise.
        """
        if not tenant_config:
            logger.debug(
                "[CONTEXT_BUILDER] No tenant_config — skipping GenWizardProxy capability check, defaulting to True"
            )
            return True

        capabilities = self._config.gen_wizard_proxy_capabilities
        if not capabilities or not capabilities.get("enabled", False):
            logger.debug("[CONTEXT_BUILDER] GenWizardProxy capability check disabled")
            return True

        capability_list = capabilities.get("capabilities", [])
        if not capability_list:
            logger.debug("[CONTEXT_BUILDER] No GenWizardProxy capabilities defined in config")
            return True

        capabilities_str = "\n".join([f"- {cap}" for cap in capability_list])

        # Mask URLs so the LLM judges intent from what the user asks, not from
        # words embedded in a URL (e.g. "modernize-legacy-cobol-app").
        import re as _re
        query_for_check = _re.sub(r"https?://\S+", "<url>", query)

        prompt = f"""You are a capability matcher for a code generation and transformation service.

Below is a list of topics GenWizardProxy can handle:

{capabilities_str}

User query: "{query_for_check}"

Determine if the user's query is related to ANY of the capabilities above.
Judge only what the user is ASKING TO DO — ignore any URLs or repository names in the query.

Respond with ONLY one word: MATCH or NO_MATCH
- MATCH: Query is related to one or more listed capabilities
- NO_MATCH: Query is outside the scope of listed capabilities
- NO_MATCH: User is only asking to clone, share, or view a repository without requesting code generation or migration"""

        response = await self._call_llm_for_synthesis(prompt, tenant_config)

        result = response.strip().upper()
        is_match = result.startswith("MATCH")

        logger.info(
            "[CONTEXT_BUILDER] GenWizardProxy capability check → %s | query: %s",
            result,
            query[:120],
        )
        return is_match

    async def build_context_with_metadata(
        self,
        *,
        messages: list[ChatMessage],
        phase: JourneyPhase,
        subject_token: str | None = None,
        tenant_config: Optional[TenantConfig] = None,
        transaction_id: str | None = None,
        product_caller: str | None = None,
        skip_em_sources: bool = False,
        allowed_context_sources: list[str] | None = None,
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
            if phase == JourneyPhase.INDICATIVE_JOURNEY:
                return ContextBuildResult(retrieval_failed=True, retrieval_failure_reason="no_match")
            return ContextBuildResult()

        search_query = self._build_search_query(messages)
        if not search_query:
            logger.warning("[CONTEXT_BUILDER] Empty search query — skipping retrieval")
            if phase == JourneyPhase.INDICATIVE_JOURNEY:
                return ContextBuildResult(retrieval_failed=True, retrieval_failure_reason="no_match")
            return ContextBuildResult()

        # For indicative_journey phase, classify only the latest user message.
        # If it's technical, also use ONLY that message as the EM search query —
        # earlier generic/greeting messages should not pollute the Method1 retrieval.
        if phase == JourneyPhase.INDICATIVE_JOURNEY:
            latest_message = self._get_latest_user_message(messages)

            # GENWIZARD_PROXY flows must bypass Method1 EM entirely
            # and go straight to the GWP static source, even though a migration query
            # would normally pass the Method1 capability check.
            if skip_em_sources:
                logger.info(
                    "[CONTEXT_BUILDER] skip_em_sources=True — removing EM sources, routing to GWP static source"
                )
                sources = [s for s in sources if s.enterprise_memory is None]
                if not sources:
                    logger.info("[CONTEXT_BUILDER] No static sources available after skip_em_sources — returning no_match")
                    return ContextBuildResult(retrieval_failed=True, retrieval_failure_reason="no_match")
                if latest_message and not await self._matches_gen_wizard_proxy_capabilities(latest_message, tenant_config):
                    logger.info(
                        "[CONTEXT_BUILDER] Query outside GenWizardProxy capabilities — returning no_match: %s",
                        latest_message[:120],
                    )
                    return ContextBuildResult(retrieval_failed=True, retrieval_failure_reason="no_match")
                # GWP capability confirmed — verify tenant is entitled to this source.
                if allowed_context_sources is not None and "GenWizardProxy" not in allowed_context_sources:
                    logger.warning(
                        "[CONTEXT_BUILDER] GenWizardProxy capability matched but tenant is not entitled "
                        "— returning not_entitled: %s",
                        latest_message[:120] if latest_message else "",
                    )
                    return ContextBuildResult(retrieval_failed=True, retrieval_failure_reason="not_entitled")
                if latest_message:
                    search_query = latest_message
            elif latest_message and not await self._is_technical_query(latest_message, tenant_config):
                logger.info(
                    "[CONTEXT_BUILDER] Generic query detected — skipping retrieval, letting LLM answer from client context: %s",
                    latest_message[:120],
                )
                # Use "generic_query" reason so journey_builder skips [EM_NO_MATCH] signal
                # and lets the LLM respond freely from the injected client_context system message.
                return ContextBuildResult(retrieval_failed=True, retrieval_failure_reason="generic_query")
            
            # Check if query matches Method1 capabilities before calling EM sources.
            # If it does NOT match, remove EM-backed sources from the list so the
            # priority loop falls through to static sources (e.g. 'GenWizardProxy').
            # Static sources are never gated by Method1 capability matching.
            if latest_message and not await self._matches_method1_capabilities(latest_message, tenant_config):
                logger.info(
                    "[CONTEXT_BUILDER] Query outside Method1 capabilities — removing EM sources, "
                    "falling through to static sources: %s",
                    latest_message[:120],
                )
                sources = [s for s in sources if s.enterprise_memory is None]
                if not sources:
                    logger.info(
                        "[CONTEXT_BUILDER] No static sources available — returning no_match"
                    )
                    return ContextBuildResult(retrieval_failed=True, retrieval_failure_reason="no_match")

                # Static sources remain (e.g. GenWizardProxy) — check if the query actually
                # matches GenWizardProxy capabilities before routing to it.
                if latest_message and not await self._matches_gen_wizard_proxy_capabilities(latest_message, tenant_config):
                    logger.info(
                        "[CONTEXT_BUILDER] Query outside GenWizardProxy capabilities — returning no_match: %s",
                        latest_message[:120],
                    )
                    return ContextBuildResult(retrieval_failed=True, retrieval_failure_reason="no_match")
                # GWP capability confirmed — verify tenant is entitled to this source.
                if allowed_context_sources is not None and "GenWizardProxy" not in allowed_context_sources:
                    logger.warning(
                        "[CONTEXT_BUILDER] GenWizardProxy capability matched but tenant is not entitled "
                        "— returning not_entitled: %s",
                        latest_message[:120] if latest_message else "",
                    )
                    return ContextBuildResult(retrieval_failed=True, retrieval_failure_reason="not_entitled")
            
            if latest_message:
                logger.info(
                    "[CONTEXT_BUILDER] Using latest user message as EM search query (dropping prior generic turns): %s",
                    latest_message[:120],
                )
                search_query = latest_message

        logger.info(
            "[CONTEXT_BUILDER] phase=%s, strategy=%s, sources=%s, query=%s",
            phase.value,
            self._config.retrieval_strategy.value,
            [s.name for s in sources],
            search_query[:120],
        )

        em_token = self._exchange_token(subject_token, sources)

        strategy = self._config.retrieval_strategy
        if strategy == RetrievalStrategy.UNION:
            results = await self._retrieve_union(
                sources, search_query, em_token, transaction_id, product_caller
            )
        elif strategy == RetrievalStrategy.SEQUENTIAL_FALLBACK:
            results = await self._retrieve_sequential(
                sources, search_query, em_token, transaction_id, product_caller
            )
        else:
            results = await self._retrieve_priority(
                sources, search_query, em_token, transaction_id, product_caller
            )

        # Filter to results with actual content; priority/sequential may return
        # an empty-chunk result to preserve the error field for failure detection.
        usable_results = [r for r in results if r.chunks]

        if not usable_results:
            reason = (
                "em_unreachable"
                if results and any(r.error for r in results)
                else "no_match"
            )
            logger.info(
                "[CONTEXT_BUILDER] No context retrieved from any source (reason=%s)", reason
            )
            from helpers.event_bus import EventBus
            from helpers.request_activity_log import ActivityCategory
            _em_msg = (
                "Enterprise Memory unavailable — using model knowledge"
                if reason == "em_unreachable"
                else "No matching content found in Enterprise Memory"
            )
            EventBus.publish(ActivityCategory.EM_RETRIEVAL, _em_msg)
            return ContextBuildResult(retrieval_failed=True, retrieval_failure_reason=reason)

        formatted, condensed_steps = await self._format_context(usable_results, tenant_config, phase=phase)
        logger.info(
            "[CONTEXT_BUILDER] Context ready — %d source(s), %d chars",
            len(usable_results),
            len(formatted),
        )

        from helpers.event_bus import EventBus
        from helpers.request_activity_log import ActivityCategory
        _source_names = ", ".join(
            r.source_name for r in usable_results if r.source_name
        ) or "Enterprise Memory"
        _total_chunks = sum(len(r.chunks) for r in usable_results)
        EventBus.publish(
            ActivityCategory.EM_RETRIEVAL,
            f"Retrieved {_total_chunks} chunk(s) from Enterprise Memory "
            f"({len(formatted):,} chars, collection: {_source_names})",
        )
        if condensed_steps:
            EventBus.publish(
                ActivityCategory.CONTEXT,
                f"Synthesised {len(condensed_steps)} condensed steps from journey knowledge",
            )

        # Extract Method One metadata from the first result that has sa_plan
        has_sa_plan = False
        selected_sa = None
        sa_plan = []
        method_one_retrieval = False
        source_name = None

        for result in usable_results:
            if result.method_one_retrieval:
                method_one_retrieval = True
                source_name = result.source_name
                if result.sa_plan:
                    has_sa_plan = True
                    selected_sa = result.selected_sa
                    sa_plan = result.sa_plan
                    break
            elif source_name is None and result.source_name:
                # Capture the first non-Method1 source name (e.g. GenWizardProxy)
                # so callers can detect which pipeline context was actually used.
                source_name = result.source_name

        # Derive a conversation title for GenWizardProxy flows from the synthesised
        # step names. Step 2 (code-gen/migration) is the most descriptive.
        # Falls back to Step 1 name, then None if no condensed steps.
        gwp_title: str | None = None
        if skip_em_sources and condensed_steps:
            _title_step = next(
                (s for s in condensed_steps if s.get("Step No.") == "Step: 2"),
                condensed_steps[0] if condensed_steps else None,
            )
            if _title_step:
                gwp_title = _title_step.get("Step Name")
                logger.info(
                    "[CONTEXT_BUILDER][GenWizardProxy] Derived conversation_title=%r from step: %s",
                    gwp_title,
                    _title_step.get("Step No."),
                )

        return ContextBuildResult(
            formatted_context=formatted,
            has_sa_plan=has_sa_plan,
            selected_sa=selected_sa,
            sa_plan=sa_plan,
            condensed_steps=condensed_steps,
            method_one_retrieval=method_one_retrieval,
            source_name=source_name,
            conversation_title=gwp_title,
        )

    # -- ask mode entry ------------------------------------------------------

    async def build_ask_mode_context(
        self,
        *,
        messages: list[ChatMessage],
        subject_token: str | None = None,
        transaction_id: str | None = None,
        product_caller: str | None = None,
    ) -> AskModeResult:
        """Retrieve context from ask-mode sources for simple Q&A.

        Uses the same retrieval strategy as journey context but queries only
        sources flagged with ``askMode: true`` in the config.
        """
        if not self._config.enabled:
            return AskModeResult()

        sources = self._config.ask_mode_sources()
        if not sources:
            logger.info("[ASK_MODE] No ask-mode sources configured")
            return AskModeResult()

        # Check if the latest user message is conversational (greeting,
        # confirmation, etc.) — skip EM retrieval entirely for these.
        _last_user = ""
        for msg in reversed(messages):
            if msg.role == "user" and msg.content:
                _last_user = (
                    msg.content
                    if isinstance(msg.content, str)
                    else " ".join(
                        b.get("text", "")
                        for b in msg.content
                        if isinstance(b, dict)
                    )
                ).strip()
                break

        if _last_user and self._is_pure_conversational_message(_last_user):
            logger.info(
                "[ASK_MODE] Conversational message detected ('%s') — skipping retrieval",
                _last_user[:60],
            )
            return AskModeResult()

        # Ask mode uses only the latest user question to avoid polluting retrieval
        # with previous turns that may be unrelated.
        search_query = _last_user[:1000] if _last_user else ""
        if not search_query:
            logger.warning("[ASK_MODE] Empty search query — skipping retrieval")
            return AskModeResult()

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
                sources, search_query, em_token, transaction_id, product_caller
            )
        elif strategy == RetrievalStrategy.SEQUENTIAL_FALLBACK:
            results = await self._retrieve_sequential(
                sources, search_query, em_token, transaction_id, product_caller
            )
        else:
            results = await self._retrieve_priority(
                sources, search_query, em_token, transaction_id, product_caller
            )

        if not results:
            logger.info("[ASK_MODE] No context retrieved from any source")
            return AskModeResult(search_attempted=True)

        all_similarities: list[float] = []
        total_chunks = 0
        source_names: list[str] = []

        # Raw Method1 artifacts preserved for AskSession persistence.
        # These are NOT truncated — they are the full artifacts from EM.
        _full_sa_plan: list[dict] = []
        _full_chunks: list[dict] = []
        _selected_sa: str | None = None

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

            # --- Method One: inject structured sa_plan steps as primary context ---
            # Planning mode runs expensive per-phase LLM synthesis; Ask Mode does
            # not need that — we format the sa_plan directly so the LLM has rich
            # material (phases, step names, descriptions, deliverables) to answer
            # detailed questions.  The brief llm_response blurb is kept as a
            # preamble so context is still grounded if sa_plan is absent.
            if result.method_one_retrieval:
                all_similarities.append(100.0)
                total_chunks += len(result.chunks)

                # Preserve raw Method1 artifacts for session follow-up drilling.
                if result.sa_plan and not _full_sa_plan:
                    _full_sa_plan = list(result.sa_plan)
                if result.selected_sa and not _selected_sa:
                    _selected_sa = result.selected_sa
                _full_chunks.extend(result.chunks)

                sa_name = result.selected_sa or "Standard Approach"

                # Preamble: brief EM summary (if present)
                if result.llm_response:
                    preamble = f"Overview: {result.llm_response.strip()}"
                    trimmed = preamble[: char_budget - chars_used]
                    if trimmed:
                        parts.append(trimmed)
                        chars_used += len(trimmed)

                # Structured plan: group steps by phase and emit each step
                if result.sa_plan and chars_used < char_budget:
                    parts.append(f"\nSolution Area: {sa_name}")
                    chars_used += len(sa_name) + 20

                    phase_groups: dict[str, list[dict]] = {}
                    for step in result.sa_plan:
                        phase = (
                            step.get("phase")
                            or step.get("Phase")
                            or "General"
                        )
                        phase_groups.setdefault(phase, []).append(step)

                    for phase_name, steps in phase_groups.items():
                        if chars_used >= char_budget:
                            break
                        phase_header = f"\nPhase: {phase_name}"
                        parts.append(phase_header)
                        chars_used += len(phase_header)

                        for step in steps:
                            if chars_used >= char_budget:
                                break
                            step_name = (
                                step.get("stepName")
                                or step.get("step_name")
                                or step.get("name")
                                or step.get("Step Name")
                                or ""
                            )
                            step_desc = (
                                step.get("stepDescription")
                                or step.get("step_description")
                                or step.get("description")
                                or step.get("Description")
                                or ""
                            )
                            deliverables = (
                                step.get("deliverables")
                                or step.get("Deliverables")
                                or ""
                            )
                            duration = (
                                step.get("duration")
                                or step.get("Duration")
                                or ""
                            )

                            step_lines = [f"  - {step_name}"]
                            if step_desc:
                                step_lines.append(f"    Description: {step_desc}")
                            if deliverables:
                                if isinstance(deliverables, list):
                                    deliverables = "; ".join(str(d) for d in deliverables)
                                step_lines.append(f"    Deliverables: {deliverables}")
                            if duration:
                                step_lines.append(f"    Duration: {duration}")

                            step_text = "\n".join(step_lines)
                            trimmed = step_text[: char_budget - chars_used]
                            parts.append(trimmed)
                            chars_used += len(trimmed)

                logger.info(
                    "[ASK_MODE] Method1 plan formatted — sa=%s phases=%d steps=%d chars_used=%d",
                    sa_name,
                    len(phase_groups) if result.sa_plan else 0,
                    len(result.sa_plan) if result.sa_plan else 0,
                    chars_used,
                )

            # --- ARC: use companion_summary from entity results ---
            elif result.entities:
                for entity in result.entities:
                    if chars_used >= char_budget:
                        break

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

                total_chunks += len(result.chunks)
                _full_chunks.extend(result.chunks)

            # --- Fallback: raw chunks when no ARC entities present ---
            else:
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

                _full_chunks.extend(result.chunks)

            parts.append(f"--- End Source: {result.source_name} ---")

        parts.append("[ASK MODE CONTEXT END]")
        formatted = "\n\n".join(parts)

        avg_sim = (
            sum(all_similarities) / len(all_similarities)
            if all_similarities
            else 0.0
        )
        max_sim = max(all_similarities) if all_similarities else 0.0

        logger.info(
            "[ASK_MODE] Context ready — %d source(s), %d chunks, %d chars, "
            "avg_similarity=%.1f%%, max_similarity=%.1f%%"
            " | sa_plan_steps=%d selected_sa=%s",
            len(results),
            total_chunks,
            len(formatted),
            avg_sim,
            max_sim,
            len(_full_sa_plan),
            _selected_sa,
        )
        return AskModeResult(
            formatted_context=formatted,
            has_context=True,
            search_attempted=True,
            avg_similarity=avg_sim,
            max_similarity=max_sim,
            total_chunks=total_chunks,
            source_names=source_names,
            full_sa_plan=_full_sa_plan,
            full_chunks=_full_chunks,
            selected_sa=_selected_sa,
        )

    # -- conversational message detection ------------------------------------

    _CONVERSATIONAL_RE = re.compile(
        r"^("
        r"h(i|ey|ello|owdy|iya)(\s+there)?[!.\s]*"
        r"|good\s*(morning|afternoon|evening|day)[!.\s]*"
        r"|what'?s\s+up[!?\s]*"
        r"|yo[!.\s]*"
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
        r"|no[,\.\s]+thank\s+you[!.\s]*"
        r"|no[!.\s]*"
        r"|nope[!.\s]*"
        r"|not?\s+(now|yet|right\s+now|at\s+this\s+time)[!.\s]*"
        r"|i'?m\s+(good|fine|ok(ay)?)[!.\s]*"
        r"|never\s*mind[!.\s]*"
        r"|cancel[!.\s]*"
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

    _INTERROGATIVE_RE = re.compile(
        r"\b(what|which|where|when|why|how|who|whose|whom)\b", re.IGNORECASE
    )

    @classmethod
    def is_conversational_message(cls, text: str) -> bool:
        """Return True if *text* is a greeting, confirmation, or short filler."""
        normalized = text.strip()
        words = normalized.split()
        if (
            len(words) <= 3
            and "?" not in normalized
            and not cls._INTERROGATIVE_RE.search(normalized)
        ):
            return True
        return bool(cls._CONVERSATIONAL_RE.match(normalized))

    @classmethod
    def _is_pure_conversational_message(cls, text: str) -> bool:
        """Stricter check used in Ask Mode: only skips retrieval for pure
        greetings, acknowledgements, and confirmations matched by the regex.

        Unlike ``is_conversational_message``, this method does NOT apply the
        3-word word-count heuristic.  Short but substantive questions such as
        "Explain SAP migration", "Tell me more", or "Describe phase 2" would
        be incorrectly silenced by that heuristic in Ask Mode, causing EM
        retrieval to be skipped and the response to fall back to LLM-only.
        """
        return bool(cls._CONVERSATIONAL_RE.match(text.strip()))

    # -- search query --------------------------------------------------------

    @staticmethod
    def _build_search_query(messages: list[ChatMessage]) -> str:
        """Extract a search query from the conversation messages.

        Uses the last 3 user messages to construct a focused query string for
        Enterprise Memory's vector similarity search.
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
                content = content.strip()
                if len(content) > 5:
                    user_texts.append(content[:500])

        if not user_texts:
            return ""

        return " ".join(user_texts[-3:])[:1000]

    @staticmethod
    def _get_latest_user_message(messages: list[ChatMessage]) -> str:
        """Return only the most recent user message for intent classification.

        Used by the LLM classifier so it evaluates the user's current intent,
        not a concatenation of all prior messages.
        """
        for msg in reversed(messages):
            if msg.role == "user" and msg.content:
                content = (
                    msg.content
                    if isinstance(msg.content, str)
                    else " ".join(
                        b.get("text", "") for b in msg.content if isinstance(b, dict)
                    )
                )
                content = content.strip()
                if content:
                    return content[:500]
        return ""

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

        Static sources (no ``enterprise_memory``) are excluded from token
        exchange since they don't make network calls.
        """
        from auth.keycloak import resolve_em_token

        em_sources = [s for s in sources if s.enterprise_memory is not None]
        if not em_sources:
            return None

        audiences = {s.enterprise_memory.auth_audience for s in em_sources}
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
    ) -> list[RetrievedContext]:
        """Priority strategy: return results from the first source that succeeds.

        If no source returns chunks, returns the last attempted result (without
        chunks) so the caller can inspect the error field to distinguish between
        a connection failure and a successful call with no matching content.
        """
        last_result: RetrievedContext | None = None
        for source in sources:
            result = await self._retrieve_from_source(
                source, query, token, transaction_id, product_caller
            )
            last_result = result
            if result and result.chunks:
                return [result]
        return [last_result] if last_result is not None else []

    async def _retrieve_sequential(
        self,
        sources: list[ContextSourceConfig],
        query: str,
        token: str | None,
        transaction_id: str | None,
        product_caller: str | None,
    ) -> list[RetrievedContext]:
        """Sequential fallback: try each source in order, stop at first success.

        If no source returns chunks, returns the last attempted result (without
        chunks) so the caller can inspect the error field to distinguish between
        a connection failure and a successful call with no matching content.
        """
        last_result: RetrievedContext | None = None
        for source in sources:
            result = await self._retrieve_from_source(
                source, query, token, transaction_id, product_caller
            )
            last_result = result
            if result and result.chunks:
                return [result]
        return [last_result] if last_result is not None else []

    async def _retrieve_union(
        self,
        sources: list[ContextSourceConfig],
        query: str,
        token: str | None,
        transaction_id: str | None,
        product_caller: str | None,
    ) -> list[RetrievedContext]:
        """Union strategy: query all sources in parallel, merge all results."""
        tasks = [
            self._retrieve_from_source(s, query, token, transaction_id, product_caller)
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

    async def _retrieve_from_source(
        self,
        source: ContextSourceConfig,
        search_query: str,
        token: str | None,
        transaction_id: str | None,
        product_caller: str | None,
    ) -> RetrievedContext | None:
        """Retrieve context from a single source.

        Routes to a static handler when ``enterprise_memory`` is absent and
        ``static_context`` is present; otherwise calls Enterprise Memory.
        """
        # --- Static source (no EM) ---
        if source.enterprise_memory is None:
            if source.static_context:
                logger.info(
                    "[CONTEXT_BUILDER] '%s' is a static source — returning inline context (%d chars)",
                    source.name,
                    len(source.static_context),
                )
                return RetrievedContext(
                    source_name=source.name,
                    classification_context=source.name,
                    chunks=[{"content": source.static_context, "score": 1.0}],
                    total_results=1,
                    search_query=search_query,
                    requires_synthesis=source.requires_synthesis,
                    method_one_retrieval=False,
                )
            logger.warning(
                "[CONTEXT_BUILDER] '%s' has no enterprise_memory and no static_context — skipping",
                source.name,
            )
            return None

        # --- Enterprise Memory source ---
        em = source.enterprise_memory
        url = f"{em.base_url.rstrip('/')}/v1/retrieval"

        headers: dict[str, str] = {
            "Content-Type": "application/json",
            "Accept": "application/json",
            "tenant-id": em.tenant_id,
            "classification-context": em.classification_context,
            "language": em.language,
            "x-productCaller": product_caller or "integration-hub",
            "x-transactionId": transaction_id or str(uuid.uuid4()),
            "trace_id": str(uuid.uuid4()),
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

        # Log API request in debug mode for Method One calls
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
                "[CONTEXT_BUILDER] Retrieving from '%s' — url=%s, tenant=%s, "
                "context=%s, chunk_limit=%d, similarity_pct=%d, auth=%s",
                source.name,
                url,
                em.tenant_id,
                em.classification_context,
                em.chunk_limit,
                em.similarity_percentage,
                "Bearer ***" if token else "none",
            )
            logger.info(
                "[CONTEXT_BUILDER] Search query for '%s': %s",
                source.name,
                search_query[:300],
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
                        llm_response=llm_response,
                        selected_sa=selected_sa,
                        sa_plan=sa_plan if isinstance(sa_plan, list) else [],
                        method_one_retrieval=em.method_one_retrieval,
                        entities=entities if isinstance(entities, list) else [],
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

    # -- Construct plan synthesis -------------------------------------------

    async def _synthesize_gen_wizard_proxy_plan(
        self,
        search_query: str,
        tenant_config: "TenantConfig",
    ) -> list[dict]:
        """Pre-synthesise a 4-step execution plan for a construct (code/greenfield) query.

        Calls the LLM with a structured prompt that forces the mandatory 4-step
        structure (Plan → Generate → Build/Deploy → Test) and returns a list of
        step dicts matching the EXECUTION_PAYLOAD schema.
        """
        import json as _json
        import re as _re

        # Mask GitHub/any URLs so the LLM cannot infer technology from repo names
        # (e.g. "modernize-legacy-cobol-app" → "<github-repo>").
        # The LLM must derive tech only from what the user explicitly stated.
        masked_query = _re.sub(
            r"https?://github\.com/\S+", "<github-repo>", search_query
        )
        masked_query = _re.sub(r"https?://\S+", "<url>", masked_query)

        prompt = f"""You are a journey planning engine for enterprise code transformation tasks.
Generate a concise execution plan for the following user request.

USER REQUEST: {masked_query[:400]}

MANDATORY RULES:
1. The plan MUST have EXACTLY 4 steps in this order:
   Step 1 — Planning/Analysis: analyse the codebase or requirements, map dependencies, identify risks.
     inferredSkills: ["code-analysis"]
   Step 2 — Code Generation: migrate or generate the full codebase.
     inferredSkills: include "code-generation" PLUS one of:
       "code-migration" for migration tasks,
       "green-field-implementation" for greenfield builds,
       "enhancements-evolution" for enhancements/refactoring.
   Step 3 — Build/Deploy: containerise the output, build a Docker image, deploy to target environment.
     inferredSkills: ["docker-deploy", "containerisation"]
   Step 4 — Test/Validate: verify the deployed service, validate outputs, confirm correctness.
     inferredSkills: ["deployment-validation"]

2. Step names must be technology-specific and derived from the USER REQUEST only.
   - If the user mentions a target technology/language/framework → use it (e.g. "Java to Go Migration").
   - If the user only provides a <github-repo> or <url> placeholder without naming a technology → use generic terms like "Codebase Analysis", "Feature Implementation", "Application Enhancement" — do NOT guess or invent a technology name.
   - For migrations: mention both source and target only if both are explicitly stated.
   - For enhancements: mention the feature being added (e.g. "User Registration Feature Enhancement").
   - For greenfield: mention the target tech only if explicitly stated (e.g. "React Task Manager App Generation").
   - NEVER assume or infer a technology from a URL, repo name, or any placeholder.

3. Descriptions: EXACTLY 2 short sentences each. What to emphasise depends on the task type:
   - MIGRATION: Sentence 1 must name both source AND target language/framework explicitly (e.g. "Analyses the COBOL codebase and maps all modules to their Python equivalents."). Sentence 2 must mention the migration artefact (e.g. "Produces a migration spec covering Python routes, data models, and dependency mappings.").
   - ENHANCEMENT: Sentence 1 must name the feature being added and the existing codebase (e.g. "Analyses the existing application to identify integration points for the user registration feature."). Sentence 2 must mention the enhancement spec or deliverable (e.g. "Produces a spec covering new endpoints, authentication models, and database schema changes.").
   - GREENFIELD: Sentence 1 must describe what is being built and for whom, including target language/framework if stated (e.g. "Analyses requirements to define the architecture for a React task manager application."). Sentence 2 must name the key output (e.g. "Produces a greenfield spec covering component structure, data models, and API contracts.").
   - If a detail (source tech, target tech, feature name) is NOT mentioned in the user request → omit it or use a generic term. Never invent specifics.

4. Phase and SubPhase assignments (fixed):
   Step 1 → Phase: "Phase 1: Analysis & Planning",  SubPhase: "Requirements Analysis"
   Step 2 → Phase: "Phase 2: Code Generation & Build", SubPhase: "Code Generation"
   Step 3 → Phase: "Phase 2: Code Generation & Build", SubPhase: "Build & Deployment"
   Step 4 → Phase: "Phase 3: Testing & Validation",   SubPhase: "Testing & Validation"

Return ONLY a valid JSON array — no markdown fences, no extra text:
[
  {{
    "Step No.": "Step: 1",
    "Phase": "Phase 1: Analysis & Planning",
    "SubPhase": "Requirements Analysis",
    "Step Name": "...",
    "Description": "...",
    "Pre-Requisite": null,
    "Execution_Mode": "agent",
    "Tool_Chain": [],
    "inferredSkills": ["..."]
  }},
  {{
    "Step No.": "Step: 2",
    "Phase": "Phase 2: Code Generation & Build",
    "SubPhase": "Code Generation",
    "Step Name": "...",
    "Description": "...",
    "Pre-Requisite": "Step: 1",
    "Execution_Mode": "agent",
    "Tool_Chain": [],
    "inferredSkills": ["...", "..."]
  }},
  {{
    "Step No.": "Step: 3",
    "Phase": "Phase 2: Code Generation & Build",
    "SubPhase": "Build & Deployment",
    "Step Name": "...",
    "Description": "...",
    "Pre-Requisite": "Step: 2",
    "Execution_Mode": "agent",
    "Tool_Chain": [],
    "inferredSkills": ["docker-deploy", "containerisation"]
  }},
  {{
    "Step No.": "Step: 4",
    "Phase": "Phase 3: Testing & Validation",
    "SubPhase": "Testing & Validation",
    "Step Name": "...",
    "Description": "...",
    "Pre-Requisite": "Step: 3",
    "Execution_Mode": "agent",
    "Tool_Chain": [],
    "inferredSkills": ["deployment-validation"]
  }}
]"""

        raw = await self._call_llm_for_synthesis(prompt, tenant_config)
        raw = raw.strip()

        # Strip markdown fences if the LLM wrapped the output despite instructions
        if raw.startswith("```"):
            parts = raw.split("```", 2)
            inner = parts[1] if len(parts) > 1 else ""
            if inner.startswith("json"):
                inner = inner[4:]
            raw = inner.rsplit("```", 1)[0].strip()

        try:
            steps = _json.loads(raw)
            if not isinstance(steps, list) or len(steps) == 0:
                raise ValueError("Expected non-empty JSON array")
            logger.info(
                "[CONTEXT_BUILDER][GenWizardProxy] Synthesis produced %d steps", len(steps)
            )
            return steps
        except Exception as exc:
            logger.error(
                "[CONTEXT_BUILDER][GenWizardProxy] Failed to parse synthesised plan: %s | raw: %s",
                exc,
                raw[:300],
            )
            return []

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
                "model": os.getenv("CHAT_MODEL", "sonnet-4-5"),
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.3,  # Lower temp for consistent output
                "max_tokens": 2000,
            }

            logger.debug("[SYNTHESIS] Calling %s with model %s", url, payload["model"])

            timeout = aiohttp.ClientTimeout(total=60)
            async with aiohttp.ClientSession(timeout=timeout) as session:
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
                        data.get("choices", [{}])[0]
                        .get("message", {})
                        .get("content", "")
                    )
        except Exception as exc:
            logger.error("[SYNTHESIS] LLM call error: %s", exc, exc_info=True)
            return ""

    async def _synthesize_phase_with_llm(
        self,
        phase_name: str,
        steps: list[dict],
        min_steps: int,
        max_steps: int,
        tenant_config: "TenantConfig",
    ) -> list[dict]:
        """Use LLM to intelligently condense one phase's steps."""

        # Build step list for this phase
        steps_text = "\n".join(
            [
                f"{i+1}. {s.get('stepName', 'Step')}: {s.get('stepDescription', '')[:150]}..."
                for i, s in enumerate(steps)
            ]
        )

        prompt = f"""You are condensing a project phase into {min_steps}-{max_steps} high-level steps grouped into sub-phases.

Phase: {phase_name}
Original steps ({len(steps)} total):
{steps_text}

Instructions:
1. Group related steps into {min_steps}-{max_steps} high-level steps
2. Assign each step a SubPhase name (2-3 SubPhases per phase, each with 1-3 steps)
3. SubPhase names MUST be short (1-3 words) and MUST NOT repeat the Phase name
4. Each condensed step should represent a logical grouping of activities
5. Use clear, action-oriented step names (3-5 words)
6. Keep descriptions to 2 sentences max

Return ONLY a JSON array, no other text:
[
  {{"subPhase": "SubPhase Name", "stepName": "Step Name Here", "description": "Two sentence description."}},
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
                    "subPhase": "",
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
                "subPhase": "",
                "stepName": s.get("stepName", ""),
                "description": s.get("stepDescription", "")[:200],
            }
            for s in steps[:min_steps]
        ]

    async def _synthesize_sa_plan_phasewise(
        self,
        sa_plan: list[dict],
        selected_sa: str,
        tenant_config: "TenantConfig",
    ) -> list[dict]:
        """Synthesize full journey by processing each phase with LLM."""

        # Group by phase
        phase_groups: dict[str, list[dict]] = {}
        for step in sa_plan:
            phase = step.get("phase", "Unknown Phase")
            if phase not in phase_groups:
                phase_groups[phase] = []
            phase_groups[phase].append(step)

        logger.info(
            "[SYNTHESIS] Starting phase-wise synthesis: %d phases, %d total steps",
            len(phase_groups),
            len(sa_plan),
        )

        # Process each phase with appropriate min/max based on size
        condensed_journey: list[dict] = []
        step_num = 0

        for phase_name, steps in phase_groups.items():
            # Determine min/max based on phase size
            if len(steps) >= 30:
                min_steps, max_steps = 5, 8
            elif len(steps) >= 15:
                min_steps, max_steps = 3, 5
            else:
                min_steps, max_steps = 2, 3

            logger.info(
                "[SYNTHESIS] Phase '%s': %d steps → target %d-%d",
                phase_name,
                len(steps),
                min_steps,
                max_steps,
            )

            # Call LLM to condense this phase
            phase_condensed = await self._synthesize_phase_with_llm(
                phase_name, steps, min_steps, max_steps, tenant_config
            )

            # Add to final journey with step numbers
            for step in phase_condensed:
                step_num += 1
                condensed_journey.append(
                    {
                        "Step No.": f"Step: {step_num}",
                        "Phase": phase_name,
                        "SubPhase": step.get("subPhase", ""),
                        "Step Name": step.get("stepName", f"Step {step_num}"),
                        "Description": step.get("description", ""),
                        "Pre-Requisite": (
                            f"Step: {step_num - 1}" if step_num > 1 else None
                        ),
                    }
                )

        logger.info(
            "[SYNTHESIS] Completed: %d total condensed steps from %d phases",
            len(condensed_journey),
            len(phase_groups),
        )

        return condensed_journey

    # -- formatting ----------------------------------------------------------

    async def _format_context(
        self,
        results: list[RetrievedContext],
        tenant_config: "TenantConfig" = None,
        phase: JourneyPhase | None = None,
    ) -> tuple[str, list[dict]]:
        """Format retrieved chunks into a context block for LLM injection.

        Returns a tuple of (formatted_string, condensed_steps) where condensed_steps
        is the list of Method1-synthesised steps (empty list if not applicable).
        The caller stores condensed_steps so the plan can be applied by code rather
        than relying on the LLM to reproduce the JSON block.
        """
        parts: list[str] = ["[ENTERPRISE MEMORY CONTEXT START]"]
        _all_condensed_steps: list[dict] = []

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
                    )
                    # Capture for code-side plan injection (avoids LLM JSON copy)
                    _all_condensed_steps = condensed_steps
                else:
                    # Fallback: simple extraction without LLM
                    logger.warning(
                        "[CONTEXT_BUILDER] No tenant_config, using simple extraction"
                    )
                    condensed_steps = []
                    step_num = 0
                    phase_groups: dict[str, list[dict]] = {}
                    for step in result.sa_plan:
                        phase = step.get("phase", "Unknown Phase")
                        if phase not in phase_groups:
                            phase_groups[phase] = []
                        phase_groups[phase].append(step)

                    for phase_name, steps in phase_groups.items():
                        for step in steps[:2]:  # Fallback: first 2 per phase
                            step_num += 1
                            condensed_steps.append(
                                {
                                    "Step No.": f"Step: {step_num}",
                                    "Phase": phase_name,
                                    "SubPhase": "",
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

                if _is_refinement:
                    pre_made_plan = f"""
[METHOD ONE REFERENCE PLAN - PRESERVE STRUCTURE]

Standard Approach: {sa_name}

INSTRUCTIONS FOR REFINEMENT:
- You MUST keep the EXACT same phases, step names, and step order from this plan.
- Do NOT add, remove, reorder, or rename any phases or steps.
- ONLY enrich the step DESCRIPTIONS by incorporating the user's context-gathering
  and step-refining answers (industry, constraints, objectives, etc.).
- Output the refined plan with the same structure but updated descriptions.
- Then emit the EXECUTION_PAYLOAD JSON with the same step names/phases but
  enriched descriptions.

**Reference Plan (preserve structure, enrich descriptions only):**

"""
                    # Build markdown representation for refinement reference
                    current_phase = ""
                    for step in condensed_steps:
                        if step["Phase"] != current_phase:
                            current_phase = step["Phase"]
                            pre_made_plan += f"\n**{current_phase}**\n\n"
                        step_no = step["Step No."].replace("Step: ", "")
                        pre_made_plan += f"- Step {step_no}: {step['Step Name']} — {step['Description']}\n"
                else:
                    pre_made_plan = f"""
[PRE-SYNTHESIZED PLAN - USE THIS EXACTLY]

Standard Approach: {sa_name}

INSTRUCTIONS: Present this plan to the user.
- Copy the JSON plan below exactly as shown
- Then ask the APPROVAL QUESTION

"""
                # COMMENTED OUT: Markdown representation (can be re-enabled later)
                # # Build markdown representation
                # **Markdown Plan:**
                # current_phase = ""
                # for step in condensed_steps:
                #     if step["Phase"] != current_phase:
                #         current_phase = step["Phase"]
                #         pre_made_plan += f"\n**{current_phase}**\n\n"
                #     step_no = step["Step No."].replace("Step: ", "")
                #     pre_made_plan += f"- Step {step_no}: {step['Step Name']} — {step['Description']}\n"

                # Build JSON representation
                if _is_refinement:
                    pre_made_plan += f"""

**Reference JSON (preserve step names and phases, enrich descriptions only):**

```json
{_json.dumps(condensed_steps, indent=2)}
```

[END METHOD ONE REFERENCE PLAN]
"""
                else:
                    # Include JSON for initial plan presentation too
                    pre_made_plan += f"""

```json
{_json.dumps(condensed_steps, indent=2)}
```

[END PRE-SYNTHESIZED PLAN - USE THIS EXACTLY]\n"""
                parts.append(pre_made_plan)
                chars_used += len(pre_made_plan)

                logger.info(
                    "[CONTEXT_BUILDER][METHOD1] Phase-wise synthesized %d condensed steps",
                    len(condensed_steps),
                )
            else:
                # For the GenWizardProxy static source, pre-synthesise the plan via LLM
                # on INDICATIVE_JOURNEY only. On refinement turns the LLM already has
                # the full plan in its conversation history — re-synthesising would
                # overwrite any user amendments.
                if (
                    result.source_name == "GenWizardProxy"
                    and phase == JourneyPhase.INDICATIVE_JOURNEY
                    and tenant_config
                    and result.search_query
                ):
                    logger.info(
                        "[CONTEXT_BUILDER][GenWizardProxy] Synthesising GenWizardProxy plan for query: %s",
                        result.search_query[:120],
                    )
                    try:
                        gen_wizard_proxy_steps = await self._synthesize_gen_wizard_proxy_plan(
                            result.search_query, tenant_config
                        )
                    except Exception as _gwp_exc:
                        logger.error(
                            "[CONTEXT_BUILDER][GenWizardProxy] _synthesize_gen_wizard_proxy_plan raised unexpectedly: %s",
                            _gwp_exc,
                            exc_info=True,
                        )
                        gen_wizard_proxy_steps = []
                    if gen_wizard_proxy_steps:
                        import json as _json

                        _all_condensed_steps = gen_wizard_proxy_steps
                        pre_made_plan = f"""
[PRE-SYNTHESIZED PLAN - USE THIS EXACTLY]

INSTRUCTIONS: Present this GenWizardProxy plan to the user.
- Welcome the user warmly (RULE #0)
- Present the plan phases and steps in plain text
- Copy the JSON block below EXACTLY as-is
- Then ask the APPROVAL QUESTION

```json
{_json.dumps(gen_wizard_proxy_steps, indent=2)}
```

[END PRE-SYNTHESIZED PLAN - USE THIS EXACTLY]
"""
                        parts.append(pre_made_plan)
                        chars_used += len(pre_made_plan)
                        logger.info(
                            "[CONTEXT_BUILDER][GenWizardProxy] Pre-synthesised %d-step GenWizardProxy plan injected",
                            len(gen_wizard_proxy_steps),
                        )
                        parts.append(f"--- End Source: {result.source_name} ---")
                        continue
                    else:
                        logger.warning(
                            "[CONTEXT_BUILDER][GenWizardProxy] Synthesis returned empty plan — "
                            "falling back to raw static context"
                        )

                # Fallback to chunks for non-Method One sources (or failed GenWizardProxy synthesis)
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

        return formatted, _all_condensed_steps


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
