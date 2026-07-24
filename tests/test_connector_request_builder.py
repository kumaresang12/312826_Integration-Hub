#!/usr/bin/env python3
"""Unit tests for the declarative connector's RequestBuilder."""

import sys
from pathlib import Path

_INNER_SRC = Path(__file__).resolve().parents[1] / "src" / "reinvention_ai_integration_hub"
if str(_INNER_SRC) not in sys.path:
    sys.path.insert(0, str(_INNER_SRC))

from services.connector.request_builder import RequestBuilder  # noqa: E402


def _ctx(**over):
    base = {
        "search_query": "how to reset password",
        "base_url": "https://em.example",
        "tenant_id": "emtenant1",
        "classification_context": "arc",
        "language": "en",
        "chunk_limit": 20,
        "similarity_percentage": 15,
        "product_caller": "IH",
        "transaction_id": "tx-1",
        "trace_id": "tr-1",
        "ingestion_id": "",
        "source_id": "",
    }
    base.update(over)
    return base


def test_em_request_templating_preserves_native_types_and_builds_url():
    request = {
        "method": "POST",
        "path": "/v1/retrieval",
        "headers": {
            "Content-Type": "application/json",
            "tenant-id": "{tenant_id}",
            "trace-id": "{trace_id}",
        },
        "body": {
            "search_query": "{search_query}",
            "chunk_limit": "{chunk_limit}",
            "filter_criteria": {"similarity_percentage": "{similarity_percentage}"},
            "arc_retrieval": True,
            "ingestion_id": "{ingestion_id}",
            "source_id": "{source_id}",
        },
        "omit_if_empty": ["ingestion_id", "source_id"],
    }
    built = RequestBuilder().build(
        request, _ctx(), base_url="https://em.example", default_timeout=60
    )

    assert built["method"] == "POST"
    assert built["url"] == "https://em.example/v1/retrieval"
    assert built["headers"]["tenant-id"] == "emtenant1"
    # Whole-placeholder int stays an int, not "20".
    assert built["body"]["chunk_limit"] == 20
    assert built["body"]["filter_criteria"]["similarity_percentage"] == 15
    assert built["body"]["arc_retrieval"] is True
    # Empty optional fields are dropped by omit_if_empty.
    assert "ingestion_id" not in built["body"]
    assert "source_id" not in built["body"]


def test_omit_if_empty_keeps_populated_optionals():
    request = {
        "method": "POST",
        "path": "/v1/retrieval",
        "body": {"ingestion_id": "{ingestion_id}"},
        "omit_if_empty": ["ingestion_id"],
    }
    built = RequestBuilder().build(
        request, _ctx(ingestion_id="ing-9"), base_url="https://em.example", default_timeout=60
    )
    assert built["body"]["ingestion_id"] == "ing-9"


def test_genwiz_request_posts_to_base_url_with_embedded_body():
    request = {
        "method": "POST",
        "headers": {"Content-Type": "application/json"},
        "body": {"question": "{search_query}", "index": "{classification_context}"},
    }
    built = RequestBuilder().build(
        request,
        _ctx(classification_context="ticket_data"),
        base_url="https://genwiz.example",
        default_timeout=120,
    )
    assert built["url"] == "https://genwiz.example"
    assert built["body"] == {
        "question": "how to reset password",
        "index": "ticket_data",
    }


def test_empty_header_values_are_dropped():
    request = {"headers": {"x-optional": "{missing}", "keep": "{tenant_id}"}}
    built = RequestBuilder().build(
        request, _ctx(), base_url="https://em.example", default_timeout=30
    )
    assert "x-optional" not in built["headers"]
    assert built["headers"]["keep"] == "emtenant1"
