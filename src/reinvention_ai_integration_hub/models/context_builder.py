"""
Context Builder configuration models.

Defines the configuration schema for the Enterprise Memory Context Builder,
which retrieves journey plan context from one or more Enterprise Memory
collections via RAG retrieval before the LLM synthesises the final plan.

The configuration is designed to be collection-agnostic and priority-driven:
add/remove/reorder sources in ``context_builder_config.json`` without code changes.
"""

from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field, model_validator

# ---------------------------------------------------------------------------
# Journey phase enum — determines when context retrieval fires
# ---------------------------------------------------------------------------


class JourneyPhase(str, Enum):
    """Phases within the journey building lifecycle.

    The Context Builder uses this to decide whether to retrieve context
    from Enterprise Memory on the current turn.
    """

    INDICATIVE_JOURNEY = "indicative_journey"
    CONTEXT_GATHERING = "context_gathering"
    REFINED_JOURNEY = "refined_journey"
    REPLAN = "replan"
    NON_PLANNING = "non_planning"


# ---------------------------------------------------------------------------
# Retrieval strategy
# ---------------------------------------------------------------------------


class RetrievalStrategy(str, Enum):
    """How results from multiple context sources are combined.

    - ``priority``             — Query in priority order; use the first source
                                 that returns results.
    - ``union``                — Query all enabled sources in parallel; merge
                                 and deduplicate results.
    - ``sequential_fallback``  — Query in order; stop at the first source
                                 that returns results, fall back to the next
                                 on empty/error.
    """

    PRIORITY = "priority"
    UNION = "union"
    SEQUENTIAL_FALLBACK = "sequential_fallback"


# ---------------------------------------------------------------------------
# Per-source Enterprise Memory connection settings
# ---------------------------------------------------------------------------


class EnterpriseMemorySourceConfig(BaseModel):
    """Connection and retrieval parameters for a single Enterprise Memory collection."""

    base_url: str = Field(
        ...,
        description="Enterprise Memory API base URL (e.g. https://host/riai/enterprise-memory).",
    )
    tenant_id: str = Field(
        ...,
        description="EM tenant-id header value (e.g. emtenant1).",
    )
    classification_context: str = Field(
        ...,
        description=(
            "EM classification-context header — this IS the collection identifier "
            "(e.g. 'method1', 'client_acme')."
        ),
    )
    language: str = Field(
        default="en",
        description="EM language header value.",
    )
    auth_audience: str = Field(
        default="enterprise-memory-backend-core",
        description="Keycloak audience for OBO token exchange.",
    )
    similarity_percentage: int = Field(
        default=50,
        ge=0,
        le=100,
        description="Minimum cosine-similarity threshold (0-100).",
    )
    chunk_limit: int = Field(
        default=10,
        ge=1,
        description="Maximum number of chunks to return.",
    )
    timeout: int = Field(
        default=30,
        ge=1,
        description="HTTP request timeout in seconds.",
    )
    method_one_retrieval: bool = Field(
        default=False,
        description="When True, indicates this is a Method One retrieval source.",
    )
    arc_retrieval: bool = Field(
        default=False,
        description="When True, the EM API is called with arc_retrieval=true to enable ARC entity resolution (companion_summary + companion_data).",
    )
    genwiz_retrieval: bool = Field(
        default=False,
        description="When True, calls the Genwizard ACN OpenAI search endpoint instead of Enterprise Memory.",
    )
    genwiz_auth_token_url: str | None = Field(
        default=None,
        description="Genwizard authentication endpoint URL (POST username/password to obtain apiToken).",
    )
    genwiz_auth_username_env_var: str = Field(
        default="GENWIZ_USERNAME",
        description="Name of the environment variable holding the Genwiz username credential.",
    )
    genwiz_auth_password_env_var: str = Field(
        default="GENWIZ_PASSWORD",
        description="Name of the environment variable holding the Genwiz password credential.",
    )


# ---------------------------------------------------------------------------
# A single context source entry in the config
# ---------------------------------------------------------------------------


class ContextSourceConfig(BaseModel):
    """One retrievable source (collection) in Enterprise Memory."""

    name: str = Field(
        ...,
        description="Human-readable name for this source (e.g. 'method1').",
    )
    enabled: bool = Field(
        default=True,
        description="Toggle this source on/off without removing it from config.",
    )
    ask_mode: bool = Field(
        default=False,
        alias="askMode",
        description=(
            "When True, this source is used exclusively for Ask Mode retrieval "
            "(simple Q&A) and is NOT included in journey planning phases."
        ),
    )
    priority: int = Field(
        default=1,
        ge=1,
        description="Lower number = higher priority. Used by 'priority' and 'sequential_fallback' strategies.",
    )
    applicable_phases: list[JourneyPhase] = Field(
        default_factory=lambda: [
            JourneyPhase.INDICATIVE_JOURNEY,
            JourneyPhase.REFINED_JOURNEY,
        ],
        description="Journey phases during which this source should be queried.",
    )
    requires_synthesis: bool = Field(
        default=False,
        description=(
            "When True, the Context Builder appends the Method One synthesizer "
            "instructions after the raw EM data so the LLM condenses granular "
            "methods into grouped phases/steps. Typical for Method One sources."
        ),
    )
    skill: str | None = Field(
        default=None,
        description=(
            "Deprecated.  Historically pointed at a per-source skill file "
            "(e.g. legacy 'ask_sap') that REPLACED the system prompt when "
            "this source returned context in ask mode.  The unified base "
            "architecture pins ``ask_mode.md`` as the system prompt for "
            "every ask-mode turn; this value is now read for telemetry / "
            "logging only and is never used to swap the system prompt.  "
            "Leave None for new sources."
        ),
    )
    event_source: str | None = Field(
        default=None,
        alias="eventSource",
        description=(
            "Label to emit in the journey_source SSE event when this source "
            "provides context. E.g. 'SAP', 'ARC'. "
            "If None, falls back to 'ARC' for backward compatibility."
        ),
    )
    enterprise_memory: EnterpriseMemorySourceConfig

    model_config = {"populate_by_name": True}


# ---------------------------------------------------------------------------
# Phase-level retrieval triggers
# ---------------------------------------------------------------------------


class RetrievalTriggers(BaseModel):
    """Controls which journey phases activate context retrieval at all."""

    indicative_journey: bool = Field(
        default=True,
        description="Retrieve context on the first turn (indicative journey).",
    )
    context_gathering: bool = Field(
        default=False,
        description="Retrieve context during Q&A turns (usually off).",
    )
    refined_journey: bool = Field(
        default=True,
        description="Retrieve context before the refined/final plan generation.",
    )
    replan: bool = Field(
        default=False,
        description="Retrieve context during user-initiated plan modifications.",
    )

    def is_active(self, phase: JourneyPhase) -> bool:
        """Return True if retrieval is enabled for the given phase."""
        _map = {
            JourneyPhase.INDICATIVE_JOURNEY: self.indicative_journey,
            JourneyPhase.CONTEXT_GATHERING: self.context_gathering,
            JourneyPhase.REFINED_JOURNEY: self.refined_journey,
            JourneyPhase.REPLAN: self.replan,
            JourneyPhase.NON_PLANNING: False,
        }
        return _map.get(phase, False)


# ---------------------------------------------------------------------------
# Top-level config
# ---------------------------------------------------------------------------


class ProjectContextConfig(BaseModel):
    """Configuration for project-level context — always mandatory across all phases.

    Unlike strategy-based ``context_sources``, the project context is not
    subject to the retrieval strategy or phase triggers.  When a project
    context block is present in the user's message, this config governs
    how the associated project documents are retrieved from Enterprise Memory.
    """

    enabled: bool = Field(
        default=True,
        description="Toggle project context handling on/off.",
    )
    enterprise_memory: EnterpriseMemorySourceConfig = Field(
        default=None,
        description="Enterprise Memory settings for retrieving project documents.",
    )


class ContextBuilderConfig(BaseModel):
    """Root configuration for the Context Builder.

    Loaded from ``config/context_builder_config.json`` (path overridable via
    ``CONTEXT_BUILDER_CONFIG_PATH`` env var).
    """

    enabled: bool = Field(
        default=True,
        description="Global kill-switch for the Context Builder.",
    )
    retrieval_strategy: RetrievalStrategy = Field(
        default=RetrievalStrategy.PRIORITY,
        description="How to combine results from multiple sources.",
    )
    max_context_chars: int = Field(
        default=30_000,
        ge=1_000,
        description="Hard cap on total characters injected into the LLM context.",
    )
    fallback_to_llm_only: bool = Field(
        default=True,
        description="If all retrievals fail, proceed without context (True) or raise (False).",
    )
    retrieval_triggers: RetrievalTriggers = Field(
        default_factory=RetrievalTriggers,
        description="Per-phase on/off switches.",
    )
    context_sources: list[ContextSourceConfig] = Field(
        default_factory=list,
        description="Ordered list of Enterprise Memory sources (strategy-based).",
    )
    project_context: ProjectContextConfig = Field(
        default_factory=ProjectContextConfig,
        description=(
            "Project-level context config — always mandatory across all phases. "
            "Not subject to retrieval strategy or priority ordering."
        ),
    )
    chat_context: ProjectContextConfig = Field(
        default_factory=ProjectContextConfig,
        description=(
            "Chat-level context config for user-uploaded documents from the chat panel. "
            "Independent collection, chunk_limit, and similarity settings from project_context."
        ),
    )

    def sources_for_phase(self, phase: JourneyPhase) -> list[ContextSourceConfig]:
        """Return enabled sources applicable to *phase*, sorted by priority.

        Excludes ask-mode-only sources — those are served via ``ask_mode_sources``.
        """
        import logging as _logging

        _logger = _logging.getLogger(__name__)
        matched = sorted(
            [
                s
                for s in self.context_sources
                if s.enabled and not s.ask_mode and phase in s.applicable_phases
            ],
            key=lambda s: s.priority,
        )
        _logger.info(
            "[CONTEXT_BUILDER] sources_for_phase(%s) — total_sources=%d, "
            "eligible=%d, names=%s",
            phase.value,
            len(self.context_sources),
            len(matched),
            [s.name for s in matched],
        )
        for s in self.context_sources:
            if not s.enabled:
                _logger.debug(
                    "[CONTEXT_BUILDER]   source '%s' SKIPPED (enabled=False)", s.name
                )
            elif s.ask_mode:
                _logger.debug(
                    "[CONTEXT_BUILDER]   source '%s' SKIPPED (ask_mode=True)", s.name
                )
            elif phase not in s.applicable_phases:
                _logger.debug(
                    "[CONTEXT_BUILDER]   source '%s' SKIPPED (phase %s not in %s)",
                    s.name,
                    phase.value,
                    [p.value for p in s.applicable_phases],
                )
        return matched

    def ask_mode_sources(self) -> list[ContextSourceConfig]:
        """Return enabled sources flagged for Ask Mode, sorted by priority."""
        return sorted(
            [s for s in self.context_sources if s.enabled and s.ask_mode],
            key=lambda s: s.priority,
        )


# ---------------------------------------------------------------------------
# Result container returned by the Context Builder
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# Project Context — parsed from <!-- PROJECT_CONTEXT --> blocks in user messages
# ---------------------------------------------------------------------------


class ProjectDocument(BaseModel):
    """A document reference within project context."""

    ingestion_id: str = Field(
        ...,
        description="Enterprise Memory ingestion ID for this document.",
    )


class ProjectContext(BaseModel):
    """Parsed project context from the UI/client ``<!-- PROJECT_CONTEXT -->`` block.

    The optional top-level ``type`` field lets the client signal the *kind* of
    project being worked on so the backend can specialise behaviour without
    re-deriving intent from chat content. Currently recognised values:

    - ``""`` / unset → generic project (default; existing behaviour).
    - ``"itsm"``    → ITSM engineering project. When set, the canvas also
      passes ``github_url``, ``github_branch``, and ``github_token`` at the
      top level so the ITSM journey can skip the in-step ``Collect GitHub
      Repository`` HITL pause and use the supplied repo end-to-end.

    GitHub fields are kept at the top level (mirroring the wire format the
    canvas already emits) rather than being nested under ``project_context``
    so that adding new project types in the future is non-breaking.
    """

    project_name: str = Field(default="", description="Name of the project.")
    project_id: str = Field(
        default="",
        description="Unique project identifier (mapped to source_id in EM API).",
    )
    project_description: str = Field(default="", description="Project description.")
    client: str = Field(default="", description="Client / account name.")
    industry: list[str] = Field(default_factory=list, description="Industry tags.")
    documents: list[ProjectDocument] = Field(
        default_factory=list,
        description="Documents attached to the project (with ingestion IDs).",
    )

    # ── Project type & ITSM-specific repository fields ───────────────────
    # These are supplied by the canvas at the top level of the
    # PROJECT_CONTEXT payload (alongside ``project_context``) so they can
    # be evolved independently from the project metadata block.
    type: str = Field(
        default="",
        description=(
            "Optional project type tag from the canvas. Recognised values: "
            "'' (generic) or 'itsm' (enables ITSM repo pre-fill)."
        ),
    )
    github_url: str = Field(
        default="",
        description=(
            "Pre-supplied GitHub repository URL (HTTPS or git@). When "
            "``type == 'itsm'`` this skips the in-step Collect GitHub "
            "Repository HITL pause."
        ),
    )
    github_branch: str = Field(
        default="",
        description=(
            "Pre-supplied GitHub branch (e.g. 'main'). Defaults to 'main' "
            "downstream when only ``github_url`` is provided."
        ),
    )
    github_token: str = Field(
        default="",
        description=(
            "Pre-supplied GitHub personal access token. Treated as a "
            "secret: never logged or echoed back into the chat-visible "
            "step plan, but forwarded to the ITSM orchestrator as "
            "step-execution metadata."
        ),
    )
    output_doc_branch: str = Field(
        default="",
        description=(
            "Branch where the generated documentation will be pushed "
            "(reverse_eng flow). Collected as Context Q4 by the skill."
        ),
    )

    # ── RCA / generic agent metadata fields ──────────────────────────────
    # Passed by the canvas alongside ITSM fields.  These flow into
    # _journey_metadata → context.metadata and are consumed by agents
    # (e.g. RCA Cross Signal Analyzer) via the LLM extraction path.
    atr_canvas_conversation_id: str = Field(
        default="",
        description=(
            "Canvas conversation/session ID for tracking agent executions "
            "(e.g. RCA). Passed through as journey metadata."
        ),
    )
    analysis_period: str = Field(
        default="",
        description=(
            "Time window for analysis (e.g. 'last 24 hours', 'last 7 days'). "
            "Used by RCA and similar analytical agents."
        ),
    )
    application: str = Field(
        default="",
        description=(
            "Target application/service name to analyze "
            "(e.g. 'payment-service', 'Active Directory')."
        ),
    )

    def has_itsm_repo(self) -> bool:
        """True when this context carries pre-supplied ITSM GitHub info."""
        return (
            (self.type or "").strip().lower() == "itsm"
            and bool(self.github_url)
        )

    @model_validator(mode="before")
    @classmethod
    def _flatten_nested_project_context(cls, data: Any) -> Any:
        """Accept both the legacy flat payload and the new ITSM envelope.

        Two wire formats are supported:

        1) Legacy flat — all fields at the top level::

               {"project_name": "...", "project_id": "...", ...}

        2) New ITSM envelope — project metadata nested under
           ``project_context`` alongside top-level ``type`` and ``github_*``
           fields::

               {
                 "type": "itsm",
                 "github_url": "...",
                 "github_branch": "main",
                 "github_token": "...",
                 "project_context": {
                   "project_id": "...",
                   "project_name": "...",
                   ...
                 }
               }

        When the new envelope shape is detected, the nested dict is shallow-
        merged into the top level so existing fields (``project_name``,
        ``project_id``, ``documents``…) populate correctly. Top-level keys
        win over nested keys to avoid silent overrides.
        """
        if not isinstance(data, dict):
            return data
        nested = data.get("project_context")
        if isinstance(nested, dict):
            merged: dict[str, Any] = dict(nested)
            for k, v in data.items():
                if k == "project_context":
                    continue
                merged[k] = v
            data = merged

        # ── reverse_eng alias normalisation ──────────────────────────────
        # The test-chat UI sends the short field names that match the
        # reverseeng-013 input_schema source object (``url``, ``branch``,
        # ``token``).  Map them to the canonical ProjectContext names so
        # the rest of the backend receives github_url / github_branch /
        # github_token as usual.  Top-level canonical names always win.
        if isinstance(data, dict) and data.get("type") == "reverse_eng":
            if data.get("url") and not data.get("github_url"):
                data["github_url"] = data["url"]
            if data.get("branch") and not data.get("github_branch"):
                data["github_branch"] = data["branch"]
            if data.get("token") and not data.get("github_token"):
                data["github_token"] = data["token"]
            if data.get("outputDocBranch") and not data.get("output_doc_branch"):
                data["output_doc_branch"] = data["outputDocBranch"]

        return data


class ChatContext(BaseModel):
    """Parsed chat context from the UI/client ``<!-- CHAT_CONTEXT -->`` block.

    Carries user-uploaded documents scoped to the current chat session.
    Unlike ProjectContext, it has no project metadata — only document references.
    """

    documents: list[ProjectDocument] = Field(
        default_factory=list,
        description="Documents uploaded in the chat panel (with ingestion IDs).",
    )


class RetrievedContext(BaseModel):
    """Result of a single Enterprise Memory retrieval call."""

    source_name: str
    classification_context: str
    chunks: list[dict[str, Any]] = Field(default_factory=list)
    total_results: int = 0
    search_query: str = ""
    requires_synthesis: bool = False
    error: str | None = None
    # ARC entity results — each has companion_summary, companion_data, entity_type, etc.
    entities: list[dict[str, Any]] = Field(default_factory=list)
    # Method One specific fields from Enterprise Memory response
    llm_response: str | None = None
    selected_sa: str | None = None
    sa_plan: list[dict[str, Any]] = Field(default_factory=list)
    method_one_retrieval: bool = False


class ContextBuildResult(BaseModel):
    """Result of the context building operation, including formatted context and metadata."""

    formatted_context: str = ""
    has_sa_plan: bool = False
    selected_sa: str | None = None
    sa_plan: list[dict[str, Any]] = Field(default_factory=list)
    condensed_sa_plan: list[dict[str, Any]] = Field(default_factory=list)
    method_one_retrieval: bool = False
    source_name: str | None = None


class AskModeResult(BaseModel):
    """Result of ask-mode Enterprise Memory retrieval with confidence metadata."""

    formatted_context: str = ""
    has_context: bool = False
    search_attempted: bool = False
    avg_similarity: float = 0.0
    max_similarity: float = 0.0
    total_chunks: int = 0
    source_names: list[str] = Field(default_factory=list)
    # Raw ARC entities forwarded as-is from EM response.
    # Each entry is the full entity object including companion_data, companion_summary, etc.
    # Canvas is responsible for rendering — no IH-side classification applied.
    entities: list[dict[str, Any]] = Field(default_factory=list)
    # Skill file name resolved from the source config that returned context.
    # Used by the caller to swap the system prompt for per-collection formatting.
    resolved_skill: str | None = None
    # Event source label resolved from the source config (e.g. 'SAP', 'ARC').
    # Used by the caller to emit the correct eventSource in the journey_source SSE event.
    resolved_event_source: str | None = None
