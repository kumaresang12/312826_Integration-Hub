"""NodeSet (``belongs_to_set``) filter helpers for the Turbopuffer adapter.

Dependency-free (stdlib only) so filter construction is unit-testable without
importing ``turbopuffer`` / ``cognee``. Turbopuffer uses structured filter
tuples, not Milvus boolean expressions — semantics mirror
``upstream_ext._milvus_nodeset`` (OR = member of any set, AND = member of all).
"""
from __future__ import annotations

from typing import List, Optional, Tuple, Union

FilterExpr = Union[Tuple[str, str, object], Tuple[str, Tuple[object, ...]]]


def belongs_to_set_filter(
    database_name: str,
    node_name: Optional[List[str]],
    node_name_filter_operator: str = "OR",
) -> FilterExpr:
    """Build a Turbopuffer filter scoped to dataset + optional NodeSet tags.

    Always scopes rows to ``database_name`` (per-dataset isolation token).
    When ``node_name`` is empty, only the dataset filter is applied.
    """
    base: FilterExpr = ("database_name", "Eq", database_name)
    if not node_name:
        return base
    if node_name_filter_operator == "AND":
        parts: Tuple[FilterExpr, ...] = (base,) + tuple(
            ("belongs_to_set", "ContainsAny", [name]) for name in node_name
        )
        return ("And", parts)
    node_filter: FilterExpr = ("belongs_to_set", "ContainsAny", list(node_name))
    return ("And", (base, node_filter))
