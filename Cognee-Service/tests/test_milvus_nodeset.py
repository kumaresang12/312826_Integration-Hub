"""Unit tests for the Milvus adapters' NodeSet (belongs_to_set) filter expr.

``belongs_to_set_filter`` translates a cognee ``node_name`` filter into a
Milvus boolean expression so multiple apps can share one dataset and be scoped
at query time. The helper lives in a dependency-free module (no pymilvus /
cognee imports), so this runs anywhere both Milvus adapters consume it.
"""
from __future__ import annotations

from upstream_ext._milvus_nodeset import (
    BELONGS_TO_SET_MAX_CAPACITY,
    BELONGS_TO_SET_MAX_LENGTH,
    belongs_to_set_filter,
)


def test_no_node_name_returns_empty():
    assert belongs_to_set_filter(None) == ""
    assert belongs_to_set_filter([]) == ""


def test_single_node_name_or():
    assert belongs_to_set_filter(["app1"]) == 'array_contains_any(belongs_to_set, ["app1"])'


def test_multiple_node_names_or():
    expr = belongs_to_set_filter(["app1", "app2"])
    assert expr == 'array_contains_any(belongs_to_set, ["app1", "app2"])'


def test_and_operator_uses_contains_all():
    expr = belongs_to_set_filter(["app1", "app2"], "AND")
    assert expr == 'array_contains_all(belongs_to_set, ["app1", "app2"])'


def test_default_operator_is_or():
    assert belongs_to_set_filter(["x"], "OR") == belongs_to_set_filter(["x"])


def test_double_quotes_are_escaped():
    assert belongs_to_set_filter(['a"b']) == 'array_contains_any(belongs_to_set, ["a\\"b"])'


def test_schema_bounds_are_positive():
    assert BELONGS_TO_SET_MAX_CAPACITY > 0
    assert BELONGS_TO_SET_MAX_LENGTH > 0
