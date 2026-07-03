"""Unit tests for Turbopuffer NodeSet filter tuples and dataset naming."""
from __future__ import annotations

from uuid import UUID

from upstream_ext._turbopuffer_isolation import dataset_db_name
from upstream_ext._turbopuffer_nodeset import belongs_to_set_filter


def test_no_node_name_dataset_only():
    assert belongs_to_set_filter("ds_abc", None) == ("database_name", "Eq", "ds_abc")
    assert belongs_to_set_filter("ds_abc", []) == ("database_name", "Eq", "ds_abc")


def test_single_node_name_or():
    filt = belongs_to_set_filter("ds_abc", ["HDFC"])
    assert filt == (
        "And",
        (("database_name", "Eq", "ds_abc"), ("belongs_to_set", "ContainsAny", ["HDFC"])),
    )


def test_multiple_node_names_or():
    filt = belongs_to_set_filter("ds_abc", ["HDFC", "tickets"])
    assert filt == (
        "And",
        (
            ("database_name", "Eq", "ds_abc"),
            ("belongs_to_set", "ContainsAny", ["HDFC", "tickets"]),
        ),
    )


def test_and_operator():
    filt = belongs_to_set_filter("ds_abc", ["HDFC", "tickets"], "AND")
    assert filt == (
        "And",
        (
            ("database_name", "Eq", "ds_abc"),
            ("belongs_to_set", "ContainsAny", ["HDFC"]),
            ("belongs_to_set", "ContainsAny", ["tickets"]),
        ),
    )


def test_dataset_db_name_matches_milvus_convention():
    uid = UUID("12345678-1234-5678-1234-567812345678")
    assert dataset_db_name(uid) == "ds_12345678_1234_5678_1234_567812345678"
