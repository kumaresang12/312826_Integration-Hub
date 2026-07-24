"""Generic, config-driven source connector engine for the Context Builder.

This package turns a context source into a fully declarative connector: a new
source is added by describing *how* to authenticate, build the request, and read
the response — with no code change. See :mod:`models.context_builder`
(``AuthConfig`` / ``RequestConfig`` / ``ResponseConfig``) for the schema and the
individual modules here for the interpreters:

  - :mod:`path_utils`         — pure dotted-path resolver + value transforms.
  - :mod:`auth_engine`        — declarative auth (token exchange, credential token…).
  - :mod:`request_builder`    — templated URL / headers / body construction.
  - :mod:`response_mapper`    — arbitrary JSON -> normalised ``RetrievedContext``.
  - :mod:`declarative_retriever` — orchestrates auth -> request -> http -> map.
"""

from services.connector.declarative_retriever import DeclarativeRetriever
from services.connector.request_builder import RequestBuilder
from services.connector.response_mapper import ResponseMapper

__all__ = [
    "DeclarativeRetriever",
    "RequestBuilder",
    "ResponseMapper",
]
