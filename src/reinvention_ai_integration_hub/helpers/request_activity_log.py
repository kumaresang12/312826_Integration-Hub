"""
RequestActivityLog
Per-request collector of structured activity entries from services.

Each entry records a category, a human-readable message, and optional metadata.
The log is drained once at summarization time and fed into the thinking summarizer
alongside the raw LLM reasoning to produce a richer "Thought process" panel.

Usage::

    log = RequestActivityLog()
    log.add(ActivityCategory.EM_RETRIEVAL, "Retrieved 4 chunks (4,441 chars)")
    log.add(ActivityCategory.MODEL_ROUTING, "Routing to bedrock-claude-3-7-sonnet")

    entries = log.drain()          # returns list, clears the log
    text    = log.format_for_prompt(entries)  # bullet list for summarizer prompt
"""

import time
from dataclasses import dataclass, field
from enum import Enum


class ActivityCategory(str, Enum):
    REQUEST_INTENT  = "REQUEST_INTENT"
    EM_RETRIEVAL    = "EM_RETRIEVAL"
    CONTEXT         = "CONTEXT"
    MODEL_ROUTING   = "MODEL_ROUTING"
    MCP_DISCOVERY   = "MCP_DISCOVERY"
    AGENT_MATCHING  = "AGENT_MATCHING"


@dataclass
class ActivityEntry:
    category: ActivityCategory
    message: str
    outcome: str | None = None
    metadata: dict | None = None
    timestamp: float = field(default_factory=time.time)


class RequestActivityLog:
    """Lightweight per-request activity collector.

    Not thread-safe — designed for use within a single async coroutine (one
    request). No locking is needed because all callers run in the same event
    loop task.
    """

    def __init__(self) -> None:
        self._entries: list[ActivityEntry] = []

    def add(
        self,
        category: ActivityCategory,
        message: str,
        outcome: str | None = None,
        metadata: dict | None = None,
    ) -> None:
        """Append a new activity entry."""
        self._entries.append(ActivityEntry(category=category, message=message, outcome=outcome, metadata=metadata))

    def drain(self) -> list[ActivityEntry]:
        """Return all entries and clear the log."""
        entries, self._entries = self._entries, []
        return entries

    def __len__(self) -> int:
        return len(self._entries)

    # ------------------------------------------------------------------
    # Subscriber interface — implements the EventBus subscriber contract.
    # Allows RequestActivityLog to be passed to EventBus.subscribe() in
    # future when a list-of-subscribers model is needed.
    # ------------------------------------------------------------------

    def on_event(
        self,
        category: ActivityCategory,
        message: str,
        outcome: str | None = None,
        metadata: dict | None = None,
    ) -> None:
        """EventBus subscriber entry point — delegates to add()."""
        self.add(category, message, outcome=outcome, metadata=metadata)

    @staticmethod
    def format_for_prompt(entries: list[ActivityEntry]) -> str:
        """Format entries as typed XML for injection into the summarizer prompt.

        Example output::

            <logs>
              <entry seq="1" type="EM_RETRIEVAL">Retrieved 3 chunks from 'method1' (3,616 chars)</entry>
              <entry seq="2" type="MODEL_ROUTING">Routing to sonnet-4-5 → extended thinking active</entry>
              <entry seq="3" type="AGENT_MATCHING">Matched 12 steps to 5 distinct agents</entry>
            </logs>
        """
        if not entries:
            return ""
        lines = []
        for i, e in enumerate(entries, 1):
            text = f"{e.message} \u2192 {e.outcome}" if e.outcome else e.message
            lines.append(f'  <entry seq="{i}" type="{e.category.value}">{text}</entry>')
        return "<logs>\n" + "\n".join(lines) + "\n</logs>"
