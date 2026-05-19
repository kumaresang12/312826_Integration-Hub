"""Scoping Session — pre-workflow scope classification state.

Holds the accumulated Q&A and document context gathered during the
scope-routing loop, before a workflow ID exists.

Lifecycle:
  S0: GENERAL      — greeting / ambiguous — loop continues
  S1: OUT_OF_DOMAIN — substantive but outside platform scope — stop
  S2: M1           — enterprise transformation — hand off to M1 path
  S3: GWP          — code build/migrate/enhance — hand off to GWP path

A ScopingSession is created on the first message of a conversation (keyed
by (tenant_id, conversation_id)) and lives until the scope is locked to S2
or S3. At that point the caller creates the workflow and transfers the
accumulated doc_content to _workflow_doc_context[wf.id]. The session object
is retained as a read-only reference so the [SCOPING CONTEXT] block can be
injected into the system context on the planning turn.
"""

from __future__ import annotations

import logging
import threading
import time
from dataclasses import dataclass, field
from enum import Enum

logger = logging.getLogger(__name__)

_TTL_SECONDS: int = 86400          # 24 hours — matches AskSession TTL
_MAX_DOC_CHARS: int = 8_000        # mirrors _workflow_doc_context cap in JBS
_MAX_QA_TURNS: int = 20            # safety ceiling; loop should exit well before this


# ---------------------------------------------------------------------------
# Bucket enum
# ---------------------------------------------------------------------------

class ScopeBucket(str, Enum):
    """Classification bucket for a scoping session.

    S0 is the default (no decision yet). The loop continues while bucket is S0.
    S1 is a terminal stop. S2 and S3 are handoff points to the existing paths.
    """
    S0 = "S0"   # GENERAL — greeting, ambiguous, no classifiable intent yet
    S1 = "S1"   # OUT_OF_DOMAIN — definitively outside platform scope
    S2 = "S2"   # M1 — enterprise transformation / methodology
    S3 = "S3"   # GWP — code generation / migration / greenfield / enhancement


# ---------------------------------------------------------------------------
# Session dataclass
# ---------------------------------------------------------------------------

@dataclass
class ScopingSession:
    """Per-conversation scoping state accumulated before workflow creation.

    Attributes:
        tenant_id:      Tenant this session belongs to.
        conv_key:       Stable conversation identifier (conversation_id or chat_id).
        bucket:         Current classification. S0 until locked.
        locked:         True once bucket is S2 or S3 and entitlement confirmed.
        qa_turns:       (question, answer) pairs from scoping turns in order.
        doc_content:    Uploaded document text captured during scoping (≤8k chars).
        routing_reason: Free-text explanation from the LLM decision JSON — for logging.
        created_at:     Unix timestamp of session creation.
        last_updated:   Unix timestamp of last mutation.
    """

    tenant_id: str
    conv_key: str
    bucket: ScopeBucket = ScopeBucket.S0
    locked: bool = False
    awaiting_confirmation: bool = False  # True after first S2/S3 decision; cleared when user confirms
    qa_turns: list[tuple[str, str]] = field(default_factory=list)
    doc_content: str = ""
    routing_reason: str = ""
    created_at: float = field(default_factory=time.time)
    last_updated: float = field(default_factory=time.time)

    # ------------------------------------------------------------------
    # Mutation helpers
    # ------------------------------------------------------------------

    def add_qa(self, question: str, answer: str) -> None:
        """Append a Q&A pair. Capped at _MAX_QA_TURNS (safety guard only)."""
        if len(self.qa_turns) < _MAX_QA_TURNS:
            self.qa_turns.append((question, answer))
        self.last_updated = time.time()

    def append_doc(self, content: str) -> None:
        """Accumulate document content up to _MAX_DOC_CHARS."""
        combined = (self.doc_content + "\n\n---\n\n" + content) if self.doc_content else content
        self.doc_content = combined[-_MAX_DOC_CHARS:]
        self.last_updated = time.time()

    def lock(self, bucket: ScopeBucket, routing_reason: str = "") -> None:
        """Lock the session to a final bucket (S2 or S3).

        Should only be called after entitlement has been confirmed by the
        caller. S1 does not lock — it terminates the session.
        """
        assert bucket in (ScopeBucket.S2, ScopeBucket.S3), (
            f"lock() called with non-handoff bucket {bucket}"
        )
        self.bucket = bucket
        self.locked = True
        self.routing_reason = routing_reason
        self.last_updated = time.time()
        logger.info(
            "[SCOPING] Session %s locked → %s | reason: %s",
            self.conv_key, bucket.value, routing_reason[:120],
        )

    def mark_out_of_domain(self, routing_reason: str = "") -> None:
        """Transition to S1 (out of domain). Session is terminal after this."""
        self.bucket = ScopeBucket.S1
        self.locked = True   # prevent re-entry on subsequent turns
        self.routing_reason = routing_reason
        self.last_updated = time.time()
        logger.info(
            "[SCOPING] Session %s → S1 OUT_OF_DOMAIN | reason: %s",
            self.conv_key, routing_reason[:120],
        )

    def is_expired(self) -> bool:
        return (time.time() - self.last_updated) > _TTL_SECONDS

    # ------------------------------------------------------------------
    # Context block for LLM injection
    # ------------------------------------------------------------------

    def build_context_block(self) -> str:
        """Format accumulated Q&A as a [SCOPING CONTEXT] block for injection.

        Injected into the system context alongside the M1 pre-synthesized plan
        so the LLM can enrich step descriptions with client-specific detail.
        The Q&A answers do NOT change the M1 plan structure — only descriptions.
        Returns an empty string if no Q&A has been accumulated.
        """
        if not self.qa_turns:
            return ""

        lines = [
            "[SCOPING CONTEXT — USE THIS TO ENRICH PLAN DESCRIPTIONS]",
            (
                "The following clarifying questions were answered by the user "
                "before the plan was generated. Use these answers to tailor "
                "step descriptions and recommendations to the user's specific "
                "context. Do NOT use them to change the plan structure, phases, "
                "or step names — those are authoritative from Method1."
            ),
            "",
        ]
        for i, (q, a) in enumerate(self.qa_turns, 1):
            lines.append(f"Q{i}: {q}")
            lines.append(f"A{i}: {a}")

        lines.append("[END SCOPING CONTEXT]")
        return "\n".join(lines)

    # ------------------------------------------------------------------
    # EM search query enrichment
    # ------------------------------------------------------------------

    def enrich_search_query(self, base_query: str) -> str:
        """Compose a richer EM search query from the original intent + Q&A answers.

        Only the answers are appended (questions add noise to semantic search).
        Result is capped at 800 chars — same ceiling as AskSession.merge_and_weight_query.
        """
        if not self.qa_turns:
            return base_query

        answer_fragments = [a for _, a in self.qa_turns if a.strip()]
        combined = base_query.strip()
        for fragment in answer_fragments:
            combined = combined + " " + fragment.strip()
        return combined[:800]


# ---------------------------------------------------------------------------
# Thread-safe store
# ---------------------------------------------------------------------------

class ScopingSessionStore:
    """Thread-safe in-memory store for per-conversation scoping sessions.

    One singleton per server process. Keyed by "<tenant_id>:<conv_id>".
    Sessions expire after _TTL_SECONDS of inactivity.
    """

    def __init__(self) -> None:
        self._sessions: dict[str, ScopingSession] = {}
        self._lock = threading.Lock()

    @staticmethod
    def _key(tenant_id: str, conv_id: str | None) -> str | None:
        if not conv_id:
            return None
        return f"{tenant_id}:{conv_id}"

    def get(self, tenant_id: str, conv_id: str | None) -> ScopingSession | None:
        """Return an existing non-expired session, or None."""
        key = self._key(tenant_id, conv_id)
        if not key:
            return None
        with self._lock:
            session = self._sessions.get(key)
            if session and session.is_expired():
                del self._sessions[key]
                return None
            return session

    def get_or_create(self, tenant_id: str, conv_id: str | None) -> ScopingSession | None:
        """Return existing session or create a new S0 one. Returns None if no conv_id."""
        key = self._key(tenant_id, conv_id)
        if not key:
            return None
        with self._lock:
            session = self._sessions.get(key)
            if session and session.is_expired():
                del self._sessions[key]
                session = None
            if session is None:
                session = ScopingSession(tenant_id=tenant_id, conv_key=conv_id or "")
                self._sessions[key] = session
                logger.info("[SCOPING] New session created — key=%s", key)
            return session

    def delete(self, tenant_id: str, conv_id: str | None) -> None:
        """Remove a session (e.g. after workflow is created and state transferred)."""
        key = self._key(tenant_id, conv_id)
        if not key:
            return
        with self._lock:
            self._sessions.pop(key, None)

    def evict_expired(self) -> int:
        """Remove all expired sessions. Returns count evicted."""
        with self._lock:
            expired = [k for k, v in self._sessions.items() if v.is_expired()]
            for k in expired:
                del self._sessions[k]
        if expired:
            logger.info("[SCOPING] Evicted %d expired session(s)", len(expired))
        return len(expired)


# ---------------------------------------------------------------------------
# Module-level singleton
# ---------------------------------------------------------------------------

_store: ScopingSessionStore | None = None
_store_lock = threading.Lock()


def get_scoping_session_store() -> ScopingSessionStore:
    """Return the process-level singleton ScopingSessionStore."""
    global _store
    if _store is None:
        with _store_lock:
            if _store is None:
                _store = ScopingSessionStore()
    return _store
