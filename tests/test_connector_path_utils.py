#!/usr/bin/env python3
"""Unit tests for the declarative connector's pure path/transform helpers."""

import sys
from pathlib import Path

_INNER_SRC = Path(__file__).resolve().parents[1] / "src" / "reinvention_ai_integration_hub"
if str(_INNER_SRC) not in sys.path:
    sys.path.insert(0, str(_INNER_SRC))

from services.connector import path_utils as pu  # noqa: E402


def test_resolve_path_dotted_and_root():
    obj = {"a": {"b": {"c": 42}}}
    assert pu.resolve_path(obj, "a.b.c") == 42
    assert pu.resolve_path(obj, "$") is obj
    assert pu.resolve_path(obj, "") is obj
    assert pu.resolve_path(obj, "a.missing") is None


def test_resolve_path_index_and_wildcard():
    obj = {"items": [{"v": 1}, {"v": 2}, {"v": 3}]}
    assert pu.resolve_path(obj, "items[0].v") == 1
    assert pu.resolve_path(obj, "items[-1].v") == 3
    assert pu.resolve_path(obj, "items[].v") == [1, 2, 3]
    assert pu.resolve_path([10, 20], "[1]") == 20


def test_pick_first_non_empty():
    obj = {"a": "", "b": None, "c": "hit", "d": "later"}
    assert pu.pick(obj, ["a", "b", "c", "d"]) == "hit"
    assert pu.pick(obj, ["a", "b"], default="fallback") == "fallback"


def test_transforms_regex_extract_and_to_int():
    specs = [
        {"op": "regex_extract", "pattern": r"\(Confidence:(\d+)%\)", "group": 1, "default": 100},
        {"op": "to_int", "default": 100},
    ]
    assert pu.apply_transforms("Answer (Confidence:80%)", specs) == 80
    # No match -> default flows through both transforms.
    assert pu.apply_transforms("no marker", specs) == 100


def test_transforms_regex_strip_returns_default_when_empty():
    specs = [{"op": "regex_strip", "pattern": r"\n?Source:[^\n]*$", "replacement": "", "default": None}]
    # Whole string is the suffix -> becomes empty -> default None.
    assert pu.apply_transforms("Source: only", specs) is None
    # Trailing suffix is stripped, leading content kept.
    assert pu.apply_transforms("Keep\nSource: x", specs) == "Keep"


def test_resolve_field_paths_then_transforms_then_default():
    fm = {
        "paths": ["missing", "value"],
        "default": "D",
        "transforms": [{"op": "upper"}],
    }
    assert pu.resolve_field({"value": "hello"}, fm) == "HELLO"
    assert pu.resolve_field({}, fm) == "D"


def test_resolve_env_markers_resolves_and_flags_missing(caplog):
    getenv = {"GENWIZ_USERNAME": "user1"}.get
    assert pu.resolve_env_markers("${env:GENWIZ_USERNAME}", getenv) == "user1"
    # Missing -> empty string (never leaks the literal marker).
    assert pu.resolve_env_markers("${env:NOPE}", getenv) == ""
    # Non-strings pass through untouched.
    assert pu.resolve_env_markers(42, getenv) == 42


def test_humanize_key():
    assert pu.humanize_key("direct_links") == "Direct Links"
