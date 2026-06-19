"""Shared constants/helpers for the alerts plane.

Lives at the bottom of the import graph (no intra-package imports) so the
engines (``pii``, ``policy``), the detectors and the ingest guard can all use
these without circular imports.
"""
from __future__ import annotations

# Default escalation shown on the Ownership panel. We don't fabricate a real
# on-call person (EM has no roster); a human owner is set via POST /{uid}/assign.
ESCALATION = "On-call → Memory Platform"


def collection_correlation(name: str) -> str:
    """Stable per-collection correlation id.

    All EM-native alerts for one collection share this id, which (a) fills the
    "Correlation ID" field and (b) lets the detail endpoint surface sibling
    alerts as *related* without a detector needing to know their uids.
    """
    return f"em:collection:{name}"
