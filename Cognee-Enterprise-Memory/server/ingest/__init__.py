"""Ingest-time helpers for Enterprise Memory.

Currently hosts the document structure-aware store router (the classifier
that decides, per uploaded document, whether to embed only (``vector``) or
also build the entity graph (``vector_graph``)). See
docs/document_routing_store_types.md.
"""
from __future__ import annotations

from .document_classifier import Classification, classify_document

__all__ = ["Classification", "classify_document"]
