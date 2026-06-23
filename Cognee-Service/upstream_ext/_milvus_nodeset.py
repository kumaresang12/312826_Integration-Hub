"""NodeSet (``belongs_to_set``) helpers shared by the Milvus adapters.

Kept dependency-free (stdlib only) so the gRPC and REST adapters share one
implementation and the filter logic is unit-testable without importing
``pymilvus`` / ``cognee``.

A node's ``belongs_to_set`` is the list of NodeSet names (e.g. ``app_id``)
supplied at ``/add`` time. ``search`` scopes results to one or more sets by
translating cognee's ``node_name`` filter into a Milvus boolean expression,
mirroring the core LanceDB adapter's ``array_has_any`` / ``array_has_all``.
"""
from __future__ import annotations

from typing import List, Optional

# Schema bounds for the ``belongs_to_set`` array field. A node can belong to
# many sets across re-cognify (union), and set names are short tags.
BELONGS_TO_SET_MAX_CAPACITY = 256
BELONGS_TO_SET_MAX_LENGTH = 512


def belongs_to_set_filter(
    node_name: Optional[List[str]],
    node_name_filter_operator: str = "OR",
) -> str:
    """Build a Milvus boolean expr scoping results to NodeSet membership.

    Returns an empty string when no ``node_name`` is given, so callers fall
    back to an unfiltered (whole-dataset) search. ``OR`` -> ``array_contains_any``
    (member of any set), ``AND`` -> ``array_contains_all`` (member of all sets).
    """
    if not node_name:
        return ""
    # Escape embedded double quotes; Milvus string literals use double quotes.
    escaped = [str(name).replace('"', '\\"') for name in node_name]
    literal = "[" + ", ".join(f'"{name}"' for name in escaped) + "]"
    fn = "array_contains_all" if node_name_filter_operator == "AND" else "array_contains_any"
    return f"{fn}(belongs_to_set, {literal})"
