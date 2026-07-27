"""add declarative connector descriptor columns to context builder sources

Adds three nullable JSONB columns to ``ih_context_builder_sources``:

* ``auth_config``     — declarative auth descriptor (token exchange / credential
                        token / bearer passthrough / static header)
* ``request_config``  — declarative HTTP request descriptor (method, url/path,
                        headers, body, templating)
* ``response_config`` — declarative response-to-``RetrievedContext`` mapping

The columns let a context source be retrieved with **zero code changes** — the
generic connector engine reads these descriptors at request time. Existing rows
are backfilled with descriptors that reproduce the previous hard-coded behaviour
exactly. The descriptors are tenant-agnostic: every value that varies per tenant
(base_url, tenant_id, classification_context, similarity, chunk_limit, language)
is injected at request time from the row's ``enterprise_memory`` descriptor via
``{placeholder}`` templating, so a single descriptor per source *type* is correct
for all tenants.

Secrets (Genwiz credentials) are referenced by ``${env:VAR}`` markers that are
resolved at request time from the process environment and are never stored in
the database.

Revision ID: 0003
Revises: 0002
Create Date: 2026-07-28
"""

from __future__ import annotations

import json
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "0003"
down_revision: Union[str, None] = "0002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


# --- Reusable descriptor building blocks ----------------------------------

_BEARER_AUTH = {
    "type": "bearer_passthrough",
    "inject_header": "authorization",
    "inject_template": "Bearer {token}",
}

_EM_HEADERS = {
    "Content-Type": "application/json",
    "Accept": "application/json",
    "tenant-id": "{tenant_id}",
    "classification-context": "{classification_context}",
    "language": "{language}",
    "x-productCaller": "{product_caller}",
    "x-transactionId": "{transaction_id}",
    "trace-id": "{trace_id}",
}

_EM_ITEM = {
    "text": {"paths": ["chunk_text", "text", "content"]},
    "similarity": {"paths": ["similarity_percentage", "cosine_similarity"]},
    "id": {"paths": ["chunk_id", "id"]},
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

_ARC_ENTITIES = {
    "path": "entities",
    "name": {"paths": ["companion_data.name", "slug"]},
    "entity_type": {"paths": ["entity_type"]},
    "slug": {"paths": ["slug"]},
    "confidence": {"paths": ["confidence"]},
    "summary": {"paths": ["companion_summary"]},
    "components": _ARC_COMPONENTS,
}


def _em_body(extra_flag: str | None) -> dict:
    body = {
        "search_query": "{search_query}",
        "chunk_limit": "{chunk_limit}",
        "filter_criteria": {"similarity_percentage": "{similarity_percentage}"},
    }
    if extra_flag:
        body[extra_flag] = True
    body["ingestion_id"] = "{ingestion_id}"
    body["source_id"] = "{source_id}"
    return body


def _em_request(extra_flag: str | None) -> dict:
    return {
        "method": "POST",
        "path": "/v1/retrieval",
        "headers": dict(_EM_HEADERS),
        "body": _em_body(extra_flag),
        "omit_if_empty": ["ingestion_id", "source_id"],
    }


# --- Full descriptor sets keyed by source "kind" --------------------------

_GENWIZ = {
    "auth": {
        "type": "credential_token",
        "token_url": "${GENWIZ_AUTH_URL}",
        "method": "POST",
        "body": {
            "username": "${env:GENWIZ_USERNAME}",
            "password": "${env:GENWIZ_PASSWORD}",
        },
        "token_path": "token",
        "expiry_path": "expirationDate",
        "expiry_format": "%d-%m-%YT%H:%M:%SZ",
        "expiry_buffer_seconds": 60,
        "inject_header": "apiToken",
        "inject_template": "{token}",
    },
    "request": {
        "method": "POST",
        "headers": {"Content-Type": "application/json"},
        "body": {"question": "{search_query}", "index": "{classification_context}"},
    },
    "response": {
        "results_path": "result",
        "item": {
            "text": {"paths": ["$"]},
            "similarity": {
                "paths": ["$"],
                "default": 100,
                "transforms": [
                    {
                        "op": "regex_extract",
                        "pattern": r"\(Confidence:(\d+)%\)",
                        "group": 1,
                        "default": 100,
                    },
                    {"op": "to_int", "default": 100},
                ],
            },
        },
        "llm_response": {
            "paths": ["result[0]", "[0]"],
            "transforms": [
                {
                    "op": "regex_strip",
                    "pattern": r"\n?Source:[^\n]*\(Confidence:\d+%\)\s*$",
                    "replacement": "",
                }
            ],
            "include_in_llm": True,
        },
    },
}

_METHOD_ONE = {
    "auth": _BEARER_AUTH,
    "request": _em_request("method_one_retrieval"),
    "response": {
        "results_path": "chunks",
        "item": _EM_ITEM,
        "total_results": {"paths": ["total_results"]},
        "llm_response": {"paths": ["llm_response"]},
        "selected_sa": {"paths": ["selected_sa"]},
        "sa_plan": {"paths": ["sa_plan"]},
    },
}

_ARC = {
    "auth": _BEARER_AUTH,
    "request": _em_request("arc_retrieval"),
    "response": {
        "results_path": "chunks",
        "item": _EM_ITEM,
        "total_results": {"paths": ["total_results"]},
        "llm_response": {"paths": ["llm_response"], "include_in_llm": True},
        "entities": _ARC_ENTITIES,
    },
}

_PLAIN_EM = {
    "auth": _BEARER_AUTH,
    "request": _em_request(None),
    "response": {
        "results_path": "chunks",
        "item": _EM_ITEM,
        "total_results": {"paths": ["total_results"]},
        "llm_response": {"paths": ["llm_response"]},
    },
}


def upgrade() -> None:
    op.add_column(
        "ih_context_builder_sources",
        sa.Column("auth_config", postgresql.JSONB(), nullable=True),
    )
    op.add_column(
        "ih_context_builder_sources",
        sa.Column("request_config", postgresql.JSONB(), nullable=True),
    )
    op.add_column(
        "ih_context_builder_sources",
        sa.Column("response_config", postgresql.JSONB(), nullable=True),
    )

    bind = op.get_bind()
    update_stmt = sa.text(
        """
        UPDATE ih_context_builder_sources
        SET auth_config = CAST(:auth AS jsonb),
            request_config = CAST(:request AS jsonb),
            response_config = CAST(:response AS jsonb)
        WHERE id = :id
        """
    )

    rows = bind.execute(
        sa.text("SELECT id, enterprise_memory FROM ih_context_builder_sources")
    ).mappings().all()

    for row in rows:
        em = row["enterprise_memory"] or {}
        if isinstance(em, str):
            em = json.loads(em)
        if em.get("genwiz_retrieval"):
            desc = _GENWIZ
        elif em.get("method_one_retrieval"):
            desc = _METHOD_ONE
        elif em.get("arc_retrieval"):
            desc = _ARC
        else:
            desc = _PLAIN_EM
        bind.execute(
            update_stmt,
            {
                "id": row["id"],
                "auth": json.dumps(desc["auth"]),
                "request": json.dumps(desc["request"]),
                "response": json.dumps(desc["response"]),
            },
        )


def downgrade() -> None:
    op.drop_column("ih_context_builder_sources", "response_config")
    op.drop_column("ih_context_builder_sources", "request_config")
    op.drop_column("ih_context_builder_sources", "auth_config")
