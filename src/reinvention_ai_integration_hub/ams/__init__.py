"""
AMS (Autonomous Management System) — ITSM journey template module
==================================================================

Provides the Method One template flow for ITSM-skill conversations:

- ``MethodOneTemplateService``  — fetches (currently hardcoded) pre-built
  journey templates; returns ``None`` to trigger LLM fallback.
- ``stream_from_itsm_template`` — standalone async generator that produces
  SSE events from an AMS template, replacing the LLM plan-generation path.

Both symbols are re-exported here so callers only need::

    from ams import MethodOneTemplateService, stream_from_itsm_template
"""

from ams.template_service import MethodOneTemplateService
from ams.itsm_streamer import stream_from_itsm_template, stream_itsm_turn2_acknowledgment

__all__ = [
    "MethodOneTemplateService",
    "stream_from_itsm_template",
    "stream_itsm_turn2_acknowledgment",
]
