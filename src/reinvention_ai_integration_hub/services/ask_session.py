"""AskSession — lightweight 3-turn Ask Mode context persistence.

Keyed by (tenant_id, chat_id or conversation_id).

Stores the last 3 Ask turns and their Method1 artifacts for iterative
follow-up drilling and handoff enrichment when the same chat later
enters Planning/Agent Mode.

Design principles:
- Retrieval is NEVER changed; this is a post-retrieval layer only.
- Only Method1 artifacts are persisted in this phase.
- Persistence is bounded: maximum _MAX_TURNS per chat, TTL of 24h.
- Planning Mode is unchanged when no Ask session exists for the chat.
- Ask session is updated only by Ask turns; Planning reads but never writes it.
"""

from __future__ import annotations

import logging
import threading
import time
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from models.context_builder import AskModeResult

logger = logging.getLogger(__name__)

_MAX_TURNS: int = 3
_TTL_SECONDS: int = 86400           # 24 hours
_MAX_STEP_CONTEXT_CHARS: int = 5_000
_MAX_CHUNKS_STORED: int = 20        # per turn


# ---------------------------------------------------------------------------
# Data structures
# ---------------------------------------------------------------------------


@dataclass
class AskTurn:
    """A single Ask Mode interaction with its retrieved Method1 artifacts."""

    user_prompt: str
    selected_sa: str | None = None
    sa_plan_map: dict[str, dict[str, Any]] = field(default_factory=dict)
    retrieved_chunks: list[dict[str, Any]] = field(default_factory=list)
    timestamp: float = field(default_factory=time.time)


@dataclass
class AskSession:
    """Per-chat Ask Mode refinement context.

    Contains the last N Ask turns (default 3) and derived artifacts from
    Method1 retrieval, enabling follow-up drilling and Planning Mode handoff.
    """

    tenant_id: str
    chat_key: str
    turns: list[AskTurn] = field(default_factory=list)
    refined_intent: str = ""
    selected_sa_history: list[str] = field(default_factory=list)
    created_at: float = field(default_factory=time.time)
    last_updated: float = field(default_factory=time.time)

    # ------------------------------------------------------------------
    # Mutation
    # ------------------------------------------------------------------

    def add_turn(self, user_prompt: str, ask_result: "AskModeResult") -> None:
        """Record a new Ask turn, evicting the oldest when over _MAX_TURNS."""
        sa_plan_map: dict[str, dict[str, Any]] = {}
        if ask_result.full_sa_plan:
            for step in ask_result.full_sa_plan:
                for key_field in ("step_name", "name", "id", "step_id"):
                    key = str(step.get(key_field, "")).strip()
                    if key:
                        sa_plan_map[key.lower()] = step

        turn = AskTurn(
            user_prompt=user_prompt,
            selected_sa=ask_result.selected_sa,
            sa_plan_map=sa_plan_map,
            retrieved_chunks=ask_result.full_chunks[:_MAX_CHUNKS_STORED],
        )
        self.turns.append(turn)
        if len(self.turns) > _MAX_TURNS:
            self.turns = self.turns[-_MAX_TURNS:]

        # Track unique Method1 solution areas explored
        if ask_result.selected_sa and ask_result.selected_sa not in self.selected_sa_history:
            self.selected_sa_history.append(ask_result.selected_sa)

        # Rolling refined intent: last N prompts joined
        self.refined_intent = " | ".join(t.user_prompt for t in self.turns)
        self.last_updated = time.time()

    # ------------------------------------------------------------------
    # Queries
    # ------------------------------------------------------------------

    def is_expired(self) -> bool:
        return (time.time() - self.last_updated) > _TTL_SECONDS

    def get_full_sa_plan_map(self) -> dict[str, dict[str, Any]]:
        """Merge sa_plan_map from all retained turns; newest turn takes priority."""
        merged: dict[str, dict[str, Any]] = {}
        for turn in self.turns:  # oldest first so newest overwrites
            merged.update(turn.sa_plan_map)
        return merged

    def get_all_chunks(self) -> list[dict[str, Any]]:
        """Deduplicated chunks from all retained turns (newest-first)."""
        seen: set[str] = set()
        out: list[dict[str, Any]] = []
        for turn in reversed(self.turns):
            for chunk in turn.retrieved_chunks:
                text = (
                    chunk.get("chunk_text")
                    or chunk.get("text")
                    or chunk.get("content")
                    or ""
                )
                if text and text not in seen:
                    seen.add(text)
                    out.append(chunk)
        return out

    def merge_and_weight_query(self, new_question: str) -> str:
        """Build a composite EM search query enriched with prior Ask context.

        Priority: new question → referenced step/SA names → refined intent.
        Returns a string capped at 800 chars suitable for EM consumption.
        This does NOT change retrieval settings; it enriches the search query
        so EM returns more targeted chunks for the current follow-up question.
        """
        parts: list[str] = [new_question.strip()]

        # If new question mentions a known step name or SA, promote that term
        question_lower = new_question.lower()
        sa_map = self.get_full_sa_plan_map()
        for key in sa_map:
            if key and len(key) > 3 and key in question_lower:
                parts.append(key)

        # Add most recently explored SA as retrieval anchor
        if self.selected_sa_history:
            parts.append(self.selected_sa_history[-1])

        # Add oldest prior Ask prompt only when there are multiple turns
        # (gives EM context of where this exploration started)
        if len(self.turns) > 1:
            oldest_prompt = self.turns[0].user_prompt
            parts.append(oldest_prompt[:200])

        # Deduplicate while preserving order
        seen: set[str] = set()
        out: list[str] = []
        for p in parts:
            p = p.strip()
            if p and p not in seen:
                seen.add(p)
                out.append(p)

        return " ".join(out)[:800]

    def find_step_context(self, question: str) -> str | None:
        """Return serialized raw context for a step/phase if the question references it.

        Matches step names case-insensitively against all retained turns.
        Returns None if no step match is found.
        """
        sa_map = self.get_full_sa_plan_map()
        question_lower = question.lower()

        for key, step in sa_map.items():
            if not key or len(key) <= 3:
                continue
            if key not in question_lower:
                continue

            parts: list[str] = []
            for field_name in (
                "step_name",
                "name",
                "description",
                "objective",
                "tasks",
                "deliverables",
                "duration",
                "resources",
            ):
                val = step.get(field_name)
                if val:
                    if isinstance(val, list):
                        val = "\n".join(f"  - {v}" for v in val if isinstance(v, str))
                    parts.append(f"{field_name}: {val}")

            raw = "\n".join(parts)[:_MAX_STEP_CONTEXT_CHARS]
            step_label = step.get("step_name") or step.get("name") or key
            return (
                f"[STEP DETAIL: {step_label}]\n"
                f"{raw}\n"
                "[END STEP DETAIL]"
            )
        return None

    def build_handoff_block(self) -> str:
        """Compact ASK_SESSION_HANDOFF block for injection into Planning Mode.

        Only emitted when at least one Ask turn exists in the session.
        Consumed by the Planning/Agent flow to enrich the journey plan with
        context already refined by the user during Ask Mode exploration.
        """
        if not self.turns:
            return ""

        lines: list[str] = [
            "[ASK_SESSION_HANDOFF]",
            (
                f"The user already explored this topic in Ask Mode over "
                f"{len(self.turns)} turn(s) in this conversation. "
                "Use the following context to align the journey plan to their "
                "already-refined understanding and avoid re-covering ground "
                "they have already examined."
            ),
        ]

        if self.selected_sa_history:
            lines.append(
                f"Method1 solution areas explored: {', '.join(self.selected_sa_history)}"
            )

        sa_map = self.get_full_sa_plan_map()
        step_names = [k for k in sa_map if k and not k.isnumeric()][:8]
        if step_names:
            lines.append(f"Steps/phases already examined: {', '.join(step_names)}")

        last_prompt = self.turns[-1].user_prompt
        lines.append(f"Most refined problem statement: {last_prompt[:300]}")

        lines.append("Prior Ask Mode questions asked:")
        for i, turn in enumerate(self.turns, 1):
            lines.append(f"  {i}. {turn.user_prompt[:150]}")

        lines.append(
            "Build the plan from where Ask Mode left off. "
            "Do not re-ask questions that have already been answered above."
        )
        lines.append("[END ASK_SESSION_HANDOFF]")
        return "\n".join(lines)


# ---------------------------------------------------------------------------
# Thread-safe store
# ---------------------------------------------------------------------------


class AskSessionStore:
    """Thread-safe in-memory store for per-chat Ask sessions.

    One singleton per server process. Sessions are keyed by
    ``<tenant_id>:<chat_id or conversation_id>``.
    """

    def __init__(self) -> None:
        self._sessions: dict[str, AskSession] = {}
        self._lock = threading.Lock()

    @staticmethod
    def _key(
        tenant_id: str,
        chat_id: str | None,
        conversation_id: str | None,
    ) -> str | None:
        identifier = chat_id or conversation_id
        if not identifier:
            return None
        return f"{tenant_id}:{identifier}"

    def get(
        self,
        tenant_id: str,
        chat_id: str | None,
        conversation_id: str | None,
    ) -> AskSession | None:
        """Return an existing non-expired session, or None."""
        key = self._key(tenant_id, chat_id, conversation_id)
        if not key:
            return None
        with self._lock:
            session = self._sessions.get(key)
            if session is not None and session.is_expired():
                del self._sessions[key]
                return None
            return session

    def get_or_create(
        self,
        tenant_id: str,
        chat_id: str | None,
        conversation_id: str | None,
    ) -> AskSession | None:
        """Return an existing session or create a new one.

        Returns None if no stable chat identity is available.
        """
        key = self._key(tenant_id, chat_id, conversation_id)
        if not key:
            return None
        with self._lock:
            session = self._sessions.get(key)
            if session is None or session.is_expired():
                session = AskSession(tenant_id=tenant_id, chat_key=key)
                self._sessions[key] = session
            return session

    def reset(
        self,
        tenant_id: str,
        chat_id: str | None,
        conversation_id: str | None,
    ) -> None:
        """Clear the Ask session for a chat (user-initiated reset)."""
        key = self._key(tenant_id, chat_id, conversation_id)
        if key:
            with self._lock:
                self._sessions.pop(key, None)
            logger.info("[ASK_SESSION] Session reset for key=%s", key)

    def cleanup_expired(self) -> int:
        """Remove all expired sessions. Returns count removed."""
        with self._lock:
            expired = [k for k, v in self._sessions.items() if v.is_expired()]
            for k in expired:
                del self._sessions[k]
        if expired:
            logger.info("[ASK_SESSION] Evicted %d expired session(s)", len(expired))
        return len(expired)


# Module-level singleton — one store per server process
_ask_session_store = AskSessionStore()


def get_ask_session_store() -> AskSessionStore:
    return _ask_session_store
