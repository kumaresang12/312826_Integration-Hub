#!/usr/bin/env python3
"""Parity + behaviour tests for the declarative connector's ResponseMapper.

These assert the config-driven mapper reproduces the previously hard-coded
Genwiz / Enterprise-Memory / ARC behaviour exactly, so a source can be migrated
to a descriptor with no observable change.
"""

import sys
from pathlib import Path

import pytest

_INNER_SRC = Path(__file__).resolve().parents[1] / "src" / "reinvention_ai_integration_hub"
if str(_INNER_SRC) not in sys.path:
    sys.path.insert(0, str(_INNER_SRC))

from services.connector.response_mapper import ResponseMapper  # noqa: E402
from services.context_builder_service import ContextBuilderService  # noqa: E402


# --- descriptor fixtures (mirror config/context_builder_config.json) --------

_GENWIZ_RESPONSE = {
    "results_path": "result",
    "item": {
        "text": {"paths": ["$"]},
        "similarity": {
            "paths": ["$"],
            "default": 100,
            "transforms": [
                {"op": "regex_extract", "pattern": r"\(Confidence:(\d+)%\)", "group": 1, "default": 100},
                {"op": "to_int", "default": 100},
            ],
        },
    },
    "llm_response": {
        "paths": ["result[0]", "[0]"],
        "transforms": [
            {"op": "regex_strip", "pattern": r"\n?Source:[^\n]*\(Confidence:\d+%\)\s*$", "replacement": ""}
        ],
    },
}

_EM_ITEM = {
    "text": {"paths": ["chunk_text", "text", "content"]},
    "similarity": {"paths": ["similarity_percentage", "cosine_similarity"]},
    "id": {"paths": ["chunk_id", "id"]},
}

_METHOD1_RESPONSE = {
    "results_path": "chunks",
    "item": _EM_ITEM,
    "total_results": {"paths": ["total_results"]},
    "llm_response": {"paths": ["llm_response"]},
    "selected_sa": {"paths": ["selected_sa"]},
    "sa_plan": {"paths": ["sa_plan"]},
}

_ARC_COMPONENTS = [
    {
        "mode": "map_object",
        "source_path": "companion_data.catalog_links",
        "output_type": "link",
        "value_field": "url",
        "label_field": "label",
        "key_type_field": "link_type",
        "key_type_map": {"direct_links": "direct"},
        "field_map": {"url": "url", "label": "label"},
    },
    {
        "mode": "static_link",
        "source_path": "companion_data.deep_link",
        "output_type": "link",
        "value_field": "url",
        "static_fields": {"label": "View in Console", "link_type": "deep_link"},
    },
    {
        "mode": "array_map",
        "source_path": "companion_data.assets",
        "filter_field": "is_featured",
        "nested_path": "catalog_links",
        "asset_name_field": "name",
        "asset_name_target": "asset",
        "output_type": "link",
        "value_field": "url",
        "label_field": "label",
        "key_type_field": "link_type",
        "key_type_map": {"direct_links": "direct"},
        "field_map": {"url": "url", "label": "label"},
    },
    {
        "mode": "split_contacts",
        "source_path": "companion_data.contacts.owner",
        "output_type": "contact",
        "value_field": "email",
        "static_fields": {"role": "owner"},
    },
    {
        "mode": "split_contacts",
        "source_path": "companion_data.contacts.poc",
        "split": ";",
        "output_type": "contact",
        "value_field": "email",
        "static_fields": {"role": "poc"},
    },
    {
        "mode": "split_contacts",
        "source_path": "companion_data.contacts.sponsor",
        "output_type": "contact",
        "value_field": "email",
        "static_fields": {"role": "sponsor"},
    },
    {
        "mode": "array_map",
        "source_path": "companion_data.client_stories",
        "output_type": "client_story",
        "field_map": {"title": "title", "description": "description", "url": "url"},
    },
    {
        "mode": "scalar",
        "source_path": "companion_data.description.short_description",
        "output_type": "description",
        "value_field": "text",
    },
]

_ARC_RESPONSE = {
    "results_path": "chunks",
    "item": _EM_ITEM,
    "total_results": {"paths": ["total_results"]},
    "llm_response": {"paths": ["llm_response"]},
    "entities": {
        "path": "entities",
        "name": {"paths": ["companion_data.name", "slug"]},
        "entity_type": {"paths": ["entity_type"]},
        "slug": {"paths": ["slug"]},
        "confidence": {"paths": ["confidence"]},
        "summary": {"paths": ["companion_summary"]},
        "components": _ARC_COMPONENTS,
    },
}


def _map(data, cfg, **kw):
    return ResponseMapper().map(
        data,
        cfg,
        source_name=kw.get("source_name", "src"),
        classification_context=kw.get("classification_context", "ctx"),
        search_query=kw.get("search_query", "q"),
        requires_synthesis=kw.get("requires_synthesis", False),
        method_one_retrieval=kw.get("method_one_retrieval", False),
    )


# --- Genwiz parity ----------------------------------------------------------

def test_genwiz_dict_shape_matches_legacy():
    data = {
        "result": [
            "Reset via the portal.\nSource: KB123 (Confidence:80%)",
            "Second answer (Confidence:60%)",
        ]
    }
    ctx = _map(data, _GENWIZ_RESPONSE, classification_context="ticket_data")

    assert ctx.chunks == [
        {"chunk_text": "Reset via the portal.\nSource: KB123 (Confidence:80%)", "similarity_percentage": 80},
        {"chunk_text": "Second answer (Confidence:60%)", "similarity_percentage": 60},
    ]
    assert ctx.total_results == 2
    # llm_response is the first result with the Source/Confidence suffix stripped.
    assert ctx.llm_response == "Reset via the portal."


def test_genwiz_no_confidence_defaults_to_100():
    data = {"result": ["Plain DB lookup answer"]}
    ctx = _map(data, _GENWIZ_RESPONSE)
    assert ctx.chunks[0]["similarity_percentage"] == 100


def test_genwiz_bare_list_shape_is_handled():
    data = ["Only answer\nSource: KB (Confidence:50%)"]
    ctx = _map(data, _GENWIZ_RESPONSE)
    assert ctx.chunks[0]["similarity_percentage"] == 50
    assert ctx.llm_response == "Only answer"


# --- Enterprise Memory / method1 parity -------------------------------------

def test_method1_chunks_and_sa_plan():
    data = {
        "chunks": [
            {"chunk_text": "c1", "similarity_percentage": 90, "chunk_id": "a"},
            {"content": "c2", "cosine_similarity": 0.7},
        ],
        "total_results": 2,
        "llm_response": "synthesised answer",
        "selected_sa": "SA-1",
        "sa_plan": [{"step": 1}],
    }
    ctx = _map(data, _METHOD1_RESPONSE, method_one_retrieval=True, requires_synthesis=True)

    assert ctx.chunks[0]["chunk_text"] == "c1"
    assert ctx.chunks[0]["similarity_percentage"] == 90
    assert ctx.chunks[1]["chunk_text"] == "c2"
    assert ctx.chunks[1]["similarity_percentage"] == 0.7
    assert ctx.total_results == 2
    assert ctx.llm_response == "synthesised answer"
    assert ctx.selected_sa == "SA-1"
    assert ctx.sa_plan == [{"step": 1}]
    assert ctx.method_one_retrieval is True
    assert ctx.requires_synthesis is True


def test_empty_response_yields_no_chunks():
    ctx = _map({"chunks": []}, _METHOD1_RESPONSE)
    assert ctx.chunks == []
    assert ctx.total_results == 0


# --- config-flagged response fields (include_in_llm / include_in_metadata) ---

def test_flagged_fields_routed_to_llm_and_metadata():
    cfg = {
        "results_path": "chunks",
        "item": _EM_ITEM,
        "total_results": {"paths": ["total_results"], "include_in_metadata": True},
        "llm_response": {"paths": ["llm_response"], "include_in_llm": True},
        "selected_sa": {"paths": ["selected_sa"], "include_in_llm": True, "include_in_metadata": True},
        "sa_plan": {"paths": ["sa_plan"]},
    }
    data = {
        "chunks": [{"chunk_text": "c1"}],
        "total_results": 3,
        "llm_response": "synthesised answer",
        "selected_sa": "SA-1",
        "sa_plan": [{"step": 1}],
    }
    ctx = _map(data, cfg)

    assert ctx.llm_fields == {"llm_response": "synthesised answer", "selected_sa": "SA-1"}
    assert ctx.metadata_fields == {"total_results": 3, "selected_sa": "SA-1"}


def test_flagged_fields_absent_when_unset_or_unresolved():
    cfg = {
        "results_path": "chunks",
        "item": _EM_ITEM,
        # Flagged but the response never resolves a value for it.
        "llm_response": {"paths": ["nope"], "include_in_metadata": True},
    }
    ctx = _map({"chunks": [{"chunk_text": "c1"}]}, cfg)
    assert ctx.llm_fields == {}
    assert ctx.metadata_fields == {}


def test_no_fields_config_yields_empty_dicts():
    ctx = _map({"chunks": [{"chunk_text": "c1"}]}, _METHOD1_RESPONSE)
    assert ctx.llm_fields == {}
    assert ctx.metadata_fields == {}


# --- ARC entity component parity vs legacy hard-coded normaliser ------------

def _rich_arc_entity():
    return {
        "entity_type": "solution",
        "slug": "acme-solution",
        "confidence": 0.876,
        "companion_summary": "A great solution.",
        "companion_data": {
            "name": "Acme Solution",
            "catalog_links": {
                "direct_links": [{"url": "https://d1", "label": "Portal"}],
                "demo_videos": [{"url": "https://v1"}],
                "microsite": "https://micro",
            },
            "deep_link": "https://console/acme",
            "assets": [
                {
                    "name": "Featured Asset",
                    "is_featured": True,
                    "catalog_links": {"direct_links": [{"url": "https://a1", "label": "Asset link"}]},
                },
                {"name": "Hidden", "is_featured": False, "catalog_links": {"x": [{"url": "https://nope"}]}},
            ],
            "contacts": {
                "owner": "owner@acme.com",
                "poc": "p1@acme.com;p2@acme.com",
                "sponsor": "sponsor@acme.com",
            },
            "client_stories": [
                {"title": "Story A", "description": "desc", "url": "https://s1"},
            ],
            "description": {"short_description": "Short desc."},
        },
    }


def test_arc_components_match_legacy_normalizer():
    entity = _rich_arc_entity()
    legacy = ContextBuilderService._normalize_entity_components(entity)

    ctx = _map({"chunks": [], "entities": [entity]}, _ARC_RESPONSE)
    declarative = ctx.entities[0]["components"]

    assert declarative == legacy


def test_arc_entity_keeps_summary_and_confidence():
    entity = _rich_arc_entity()
    ctx = _map({"chunks": [], "entities": [entity]}, _ARC_RESPONSE)
    enriched = ctx.entities[0]
    # Raw keys preserved for the ask-mode text formatter.
    assert enriched["companion_summary"] == "A great solution."
    assert enriched["confidence"] == 0.876
    assert enriched["name"] == "Acme Solution"


# --- Zero-code extensibility: a brand-new source shape, config only ---------

def test_new_source_shape_mapped_with_no_code():
    """A previously-unknown API response is mapped purely from a descriptor."""
    new_source_response = {
        "results_path": "data.hits",
        "item": {
            "text": {"paths": ["body", "snippet"]},
            "similarity": {"paths": ["score"], "transforms": [{"op": "multiply", "factor": 100}]},
            "id": {"paths": ["doc_id"]},
        },
        "total_results": {"paths": ["data.count"]},
    }
    data = {
        "data": {
            "count": 2,
            "hits": [
                {"doc_id": "x1", "body": "first hit", "score": 0.9},
                {"doc_id": "x2", "snippet": "second hit", "score": 0.5},
            ],
        }
    }
    ctx = _map(data, new_source_response)
    assert ctx.total_results == 2
    assert ctx.chunks[0] == {"doc_id": "x1", "body": "first hit", "score": 0.9,
                             "chunk_text": "first hit", "similarity_percentage": 90.0, "chunk_id": "x1"}
    assert ctx.chunks[1]["chunk_text"] == "second hit"
    assert ctx.chunks[1]["similarity_percentage"] == 50.0


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-v"]))
