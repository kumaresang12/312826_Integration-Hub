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
from typing import Any, Optional

from pydantic import BaseModel, Field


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
        description=(
            "When True, the EM API is called with arc_retrieval=true to enable "
            "ARC entity resolution (companion_summary + companion_data)."
        ),
    )


# ---------------------------------------------------------------------------
# A single context source entry in the config
# ---------------------------------------------------------------------------


class ContextSourceConfig(BaseModel):
    """One retrievable source in the Context Builder.

    Supports two modes:
    - Enterprise Memory (EM) source: set ``enterprise_memory`` with connection config.
    - Static source: set ``static_context`` with a plain-text string that is
      returned directly as context without any network call.
    """

    name: str = Field(
        ...,
        description="Human-readable name for this source (e.g. 'method1', 'GenWizardProxy').",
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
    enterprise_memory: Optional[EnterpriseMemorySourceConfig] = Field(
        default=None,
        description="EM connection config. Required for Enterprise Memory sources. Omit for static sources.",
    )
    static_context: Optional[str] = Field(
        default=None,
        description=(
            "Static plain-text context returned directly without any network call. "
            "Used for sources that supply their own fixed context (e.g. 'GenWizardProxy')."
        ),
    )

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
    method1_capabilities: dict = Field(
        default_factory=lambda: {
            "enabled": False,
            "require_capability_match": True,
            "capabilities": []
        },
        description="Method1 capability matcher configuration for pre-filtering queries before EM retrieval.",
    )
    gen_wizard_proxy_capabilities: dict = Field(
        default_factory=lambda: {
            "enabled": False,
            "require_capability_match": True,
            "capabilities": []
        },
        description="GenWizardProxy capability matcher configuration for pre-filtering code/tech queries before routing to the static source.",
    )
    retrieval_triggers: RetrievalTriggers = Field(
        default_factory=RetrievalTriggers,
        description="Per-phase on/off switches.",
    )
    context_sources: list[ContextSourceConfig] = Field(
        default_factory=list,
        description="Ordered list of Enterprise Memory sources.",
    )

    def sources_for_phase(self, phase: JourneyPhase) -> list[ContextSourceConfig]:
        """Return enabled sources applicable to *phase*, sorted by priority."""
        return sorted(
            [
                s
                for s in self.context_sources
                if s.enabled and not s.ask_mode and phase in s.applicable_phases
            ],
            key=lambda s: s.priority,
        )

    def ask_mode_sources(self) -> list[ContextSourceConfig]:
        """Return enabled sources flagged for Ask Mode, sorted by priority."""
        return sorted(
            [s for s in self.context_sources if s.enabled and s.ask_mode],
            key=lambda s: s.priority,
        )


# ---------------------------------------------------------------------------
# Result container returned by the Context Builder
# ---------------------------------------------------------------------------


class RetrievedContext(BaseModel):
    """Result of a single Enterprise Memory retrieval call."""

    source_name: str
    classification_context: str
    chunks: list[dict[str, Any]] = Field(default_factory=list)
    total_results: int = 0
    search_query: str = ""
    requires_synthesis: bool = False
    error: str | None = None
    # Method One specific fields from Enterprise Memory response
    llm_response: str | None = None
    selected_sa: str | None = None
    sa_plan: list[dict[str, Any]] = Field(default_factory=list)
    method_one_retrieval: bool = False
    # ARC entity results (companion_summary + companion_data)
    entities: list[dict[str, Any]] = Field(default_factory=list)


class ContextBuildResult(BaseModel):
    """Result of the context building operation, including formatted context and metadata."""

    formatted_context: str = ""
    has_sa_plan: bool = False
    selected_sa: str | None = None
    sa_plan: list[dict[str, Any]] = Field(default_factory=list)
    condensed_steps: list[dict[str, Any]] = Field(default_factory=list)
    method_one_retrieval: bool = False
    source_name: str | None = None
    retrieval_failed: bool = False
    retrieval_failure_reason: str | None = None  # 'em_unreachable' | 'no_match'
    conversation_title: str | None = None  # Pre-derived title for frontend display (GWP flows)


class AskModeResult(BaseModel):
    """Result of ask-mode Enterprise Memory retrieval with confidence metadata."""

    formatted_context: str = ""
    has_context: bool = False
    search_attempted: bool = False
    avg_similarity: float = 0.0
    max_similarity: float = 0.0
    total_chunks: int = 0
    source_names: list[str] = Field(default_factory=list)

    # Raw Method1 artifacts preserved for Ask session persistence and
    # step/phase follow-up drilling.  Not injected into the prompt directly;
    # the AskSession layer selects the relevant slice per turn.
    full_sa_plan: list[dict[str, Any]] = Field(
        default_factory=list,
        description="Raw Method1 sa_plan steps (uncompressed).",
    )
    full_chunks: list[dict[str, Any]] = Field(
        default_factory=list,
        description="All retrieved chunks before prompt-assembly truncation.",
    )
    selected_sa: str | None = Field(
        default=None,
        description="Method1 solution area selected for this retrieval.",
    )
