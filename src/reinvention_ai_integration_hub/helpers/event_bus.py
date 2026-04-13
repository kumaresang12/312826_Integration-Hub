"""
In-Process EventBus
Lightweight observer hub for per-request activity events.

Services call EventBus.publish() without knowing who is listening.
At request setup, call EventBus.setup_request(log) to register a
RequestActivityLog as the subscriber for this request's async context.

Python's contextvars.ContextVar ensures each asyncio Task/coroutine
inherits a copy of the context — so background tasks spawned with
asyncio.create_task() share the same RequestActivityLog object reference,
meaning publish() calls from those tasks accumulate into the parent's
log without any locking.

Usage::

    # At request boundary (once per request):
    log = RequestActivityLog()
    EventBus.setup_request(log)

    # In any service, with no reference to the log:
    EventBus.publish(ActivityCategory.EM_RETRIEVAL, "Retrieved 3 chunks...")

    # At summarisation time:
    log = EventBus.get_activity_log()
    entries = log.drain() if log else []

Extending (future subscribers)::

    # Register a second subscriber at request setup — zero service changes:
    EventBus.subscribe(MetricsCollector())
"""

from __future__ import annotations

import logging
from contextvars import ContextVar
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from helpers.request_activity_log import ActivityCategory, RequestActivityLog

logger = logging.getLogger(__name__)

# Per-request ContextVar — stores the active RequestActivityLog.
# Default is None so publish() is a no-op outside planning mode and in tests.
_current_activity_log: ContextVar["RequestActivityLog | None"] = ContextVar(
    "_current_activity_log", default=None
)

# Per-request list of additional subscribers (for future extensibility).
# Each subscriber must implement on_event(category, message, outcome, metadata).
_current_subscribers: ContextVar[list] = ContextVar(
    "_current_subscribers", default=[]
)


class EventBus:
    """Singleton-style namespace — all methods are static/class-level."""

    @staticmethod
    def setup_request(log: "RequestActivityLog") -> None:
        """Register a RequestActivityLog as the active subscriber for this request context.

        Call once at request setup (inside generate_stream, before any service calls).
        The ContextVar is inherited by asyncio tasks spawned from this context.
        """
        _current_activity_log.set(log)
        _current_subscribers.set([])
        logger.debug("[EventBus] Request context initialised with RequestActivityLog id=%d", id(log))

    @staticmethod
    def subscribe(subscriber) -> None:
        """Add an additional subscriber for this request context.

        The subscriber must implement:
            on_event(category, message, outcome=None, metadata=None) -> None

        Call after setup_request() during request setup.
        """
        current = _current_subscribers.get()
        # ContextVar holds a reference to the list object inherited by tasks —
        # mutate in-place so background tasks see the same subscriber list.
        current.append(subscriber)
        logger.debug("[EventBus] Subscriber added: %s", type(subscriber).__name__)

    @staticmethod
    def publish(
        category: "ActivityCategory",
        message: str,
        outcome: str | None = None,
        metadata: dict | None = None,
    ) -> None:
        """Publish an activity event to all registered subscribers.

        Silent no-op when no subscriber is registered (outside planning mode,
        in unit tests, or in execution paths that don't call setup_request).
        Services need no guard clauses — just call publish() freely.
        """
        log = _current_activity_log.get()
        if log is not None:
            log.add(category, message, outcome=outcome, metadata=metadata)

        for subscriber in _current_subscribers.get():
            try:
                subscriber.on_event(category, message, outcome=outcome, metadata=metadata)
            except Exception:
                logger.warning(
                    "[EventBus] Subscriber %s raised during on_event — skipping",
                    type(subscriber).__name__,
                    exc_info=True,
                )

    @staticmethod
    def get_activity_log() -> "RequestActivityLog | None":
        """Return the active RequestActivityLog for this request context, or None.

        Used by stream_response_builder to drain entries at summarisation time.
        """
        return _current_activity_log.get()
