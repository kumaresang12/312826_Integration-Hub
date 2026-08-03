"""Ask AI request model.

The endpoint expects a single user question and the conversation it belongs to.
The Enterprise Memory ``collection_id`` and ``app_id`` (nodeset) are optional:
when omitted, Integration Hub resolves them automatically from the query.

Required:
    query           — the user's question / input text
    conversation_id — conversation this turn belongs to (forwarded to EM)

Optional:
    collection_id   — Enterprise Memory collection to search (auto-resolved if
                      omitted)
    app_id          — Enterprise Memory nodeset to scope the search (auto-resolved
                      if omitted; whole collection is searched when unresolved)
    metadata_id     — caller-supplied correlation/metadata identifier
"""

from __future__ import annotations

from pydantic import BaseModel, Field, field_validator


class AskAiRequest(BaseModel):
    """Payload for ``POST /v1/ask-ai/stream``."""

    model_config = {"extra": "ignore"}

    query: str = Field(..., description="The user's question / input text")
    conversation_id: str = Field(
        ..., description="Conversation id this turn belongs to (forwarded to EM)"
    )
    collection_id: str | None = Field(
        default=None,
        description="Enterprise Memory collection id (auto-resolved when omitted)",
    )
    app_id: str | None = Field(
        default=None,
        description="Enterprise Memory nodeset/app id (auto-resolved when omitted)",
    )
    metadata_id: str | None = Field(
        default=None, description="Optional caller-supplied correlation/metadata id"
    )

    @field_validator("query", "conversation_id")
    @classmethod
    def _not_blank(cls, value: str) -> str:
        if value is None or not str(value).strip():
            raise ValueError("must not be empty")
        return str(value).strip()

    @field_validator("collection_id", "app_id")
    @classmethod
    def _blank_to_none(cls, value: str | None) -> str | None:
        if value is None:
            return None
        stripped = str(value).strip()
        return stripped or None
