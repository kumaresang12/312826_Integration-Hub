"""Turbopuffer vector-store adapter for upstream cognee 1.1.

Why this lives here (and is not ``pip install``ed)
=================================================

cognee ships only LanceDB / PGVector / ChromaDB / Neptune in its core
``create_vector_engine`` factory; every other vector store is a
*community adapter*. The published package
``cognee-community-vector-adapter-turbopuffer`` would be the normal install,
BUT its metadata HARD-PINS ``cognee==1.0.9`` and caps Python at 3.13 — so a
plain ``pip install`` would downgrade this deployment's ``cognee==1.1.0`` and
pip would refuse the wheel on a Python 3.14 venv anyway.

So we VENDOR the adapter here (adapted from the community package) and register
it via ``run_upstream_cognee.py``. The only runtime dependency is ``turbopuffer``
(see ``requirements-upstream.txt``).

Source: topoteretes/cognee-community ``packages/vector/turbopuffer`` (Apache-2.0),
adapted for cognee 1.1 + ``belongs_to_set`` merge on re-cognify.

Per-dataset isolation
=====================
Namespaces are ``{database_name}_{collection_name}`` where ``database_name`` is
the cognee dataset token (``ds_<uuid>`` from the dataset-database handler).

NodeSet (``node_name`` / ``belongs_to_set``) sub-filtering
==========================================================
``search`` / ``batch_search`` honour ``node_name`` via Turbopuffer
``ContainsAny`` / ``And`` filters (see ``_turbopuffer_nodeset``).
"""

from __future__ import annotations

import asyncio
import os
from datetime import datetime
from typing import Any, List, Optional, Union, get_args, get_origin
from uuid import UUID

import turbopuffer
from cognee.infrastructure.databases.exceptions import MissingQueryParameterError
from cognee.infrastructure.databases.vector.embeddings.EmbeddingEngine import (
    EmbeddingEngine,
)
from cognee.infrastructure.databases.vector.exceptions import CollectionNotFoundError
from cognee.infrastructure.databases.vector.models.ScoredResult import ScoredResult
from cognee.infrastructure.engine import DataPoint
from cognee.infrastructure.engine.utils import parse_id
from cognee.shared.logging_utils import get_logger

from upstream_ext._turbopuffer_nodeset import belongs_to_set_filter as _nodeset_filter

logger = get_logger("TurbopufferAdapter")

# Turbopuffer filterable attribute size limit is 4096 bytes.
_MAX_ATTR_BYTES = 4096


class IndexSchema(DataPoint):
    text: str

    metadata: dict = {"index_fields": ["text"]}
    belongs_to_set: List[str] = []


def _serialize_value(value: Any) -> Any:
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, UUID):
        return str(value)
    if isinstance(value, dict):
        return str({k: _serialize_value(v) for k, v in value.items()})
    if isinstance(value, list):
        serialized = [_serialize_value(v) for v in value]
        if all(isinstance(v, str) for v in serialized):
            return serialized
        return str(serialized)
    return value


def _coerce_vector(value: Any) -> list[float]:
    if hasattr(value, "tolist") and not isinstance(value, (str, bytes, bytearray)):
        value = value.tolist()
    if isinstance(value, tuple):
        value = list(value)
    if not isinstance(value, list):
        raise TypeError(f"Vector must be a list-like value, got {type(value).__name__}")
    return [float(v) for v in value]


def _truncate_large_values(payload: dict[str, Any]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in payload.items():
        if isinstance(value, str) and len(value.encode("utf-8")) > _MAX_ATTR_BYTES:
            encoded = value.encode("utf-8")[: _MAX_ATTR_BYTES - 3]
            result[key] = encoded.decode("utf-8", errors="ignore") + "..."
        else:
            result[key] = value
    return result


def _strip_optional(annotation: Any) -> Any:
    origin = get_origin(annotation)
    if origin is Union:
        args = [arg for arg in get_args(annotation) if arg is not type(None)]
        if len(args) == 1:
            return args[0]
    return annotation


def _annotation_to_turbopuffer_type(annotation: Any) -> str | None:
    annotation = _strip_optional(annotation)
    origin = get_origin(annotation)

    if origin in (list, List):
        args = get_args(annotation)
        if len(args) != 1:
            return None
        item_type = _strip_optional(args[0])
        if item_type is str:
            return "[]string"
        if item_type is int:
            return "[]int"
        if item_type is float:
            return "[]float"
        if item_type is bool:
            return "[]bool"
        if item_type is UUID:
            return "[]uuid"
        if item_type is datetime:
            return "[]datetime"
        return None

    if annotation is bool:
        return "bool"
    if annotation is int:
        return "int"
    if annotation is float:
        return "float"
    if annotation is str:
        return "string"
    if annotation is UUID:
        return "uuid"
    if annotation is datetime:
        return "datetime"
    return None


def _infer_turbopuffer_attribute_type(value: Any) -> str | None:
    if isinstance(value, bool):
        return "bool"
    if isinstance(value, int):
        return "int"
    if isinstance(value, float):
        return "float"
    if isinstance(value, str):
        return "string"
    if isinstance(value, list):
        if all(isinstance(item, str) for item in value):
            return "[]string"
        if all(isinstance(item, bool) for item in value):
            return "[]bool"
        if all(isinstance(item, int) and not isinstance(item, bool) for item in value):
            return "[]int"
        if all(isinstance(item, (int, float)) and not isinstance(item, bool) for item in value):
            return "[]float"
    return None


def _merge_turbopuffer_types(existing_type: str, new_type: str) -> str:
    if existing_type == new_type:
        return existing_type
    if {existing_type, new_type} == {"int", "float"}:
        return "float"
    if {existing_type, new_type} == {"[]int", "[]float"}:
        return "[]float"
    return existing_type


def _build_write_schema(data_points: list[DataPoint], rows: list[dict[str, Any]]) -> dict[str, str]:
    schema: dict[str, str] = {}
    for data_point in data_points:
        for key, field in data_point.model_fields.items():
            inferred_type = _annotation_to_turbopuffer_type(field.annotation)
            if inferred_type is None:
                continue
            if key not in schema:
                schema[key] = inferred_type
            else:
                schema[key] = _merge_turbopuffer_types(schema[key], inferred_type)

    for row in rows:
        for key, value in row.items():
            if key in ("id", "vector"):
                continue
            if value is None:
                continue
            inferred_type = _infer_turbopuffer_attribute_type(value)
            if inferred_type is None:
                continue
            if key not in schema:
                schema[key] = inferred_type
            else:
                schema[key] = _merge_turbopuffer_types(schema[key], inferred_type)
    return schema


def _row_dist(row: Any) -> float:
    if isinstance(row, dict):
        return float(row.get("$dist", 0.0))
    extra = getattr(row, "model_extra", None) or {}
    if "$dist" in extra:
        return float(extra["$dist"])
    return float(getattr(row, "$dist", 0.0))


def _row_payload(row: Any, include_vector: bool = False) -> dict[str, Any] | None:
    if isinstance(row, dict):
        payload = {k: v for k, v in row.items() if k not in ("$dist", "vector")}
    else:
        extra = getattr(row, "model_extra", None) or {}
        payload = {k: v for k, v in extra.items() if k not in ("$dist",)}
    payload["id"] = parse_id(str(getattr(row, "id", payload.get("id"))))
    if include_vector:
        vec = payload.pop("vector", None) or getattr(row, "vector", None)
        if vec is not None:
            payload["vector"] = vec
    return payload


class TurbopufferAdapter:
    """Turbopuffer-backed ``VectorDBInterface`` for cognee 1.1."""

    name = "Turbopuffer"

    def __init__(
        self,
        url: str | None = None,
        api_key: str | None = None,
        embedding_engine: EmbeddingEngine | None = None,
        database_name: str = "cognee_db",
        vector_db_key: str | None = None,
        vector_db_url: str | None = None,
        vector_db_name: str | None = None,
        **_: Any,
    ) -> None:
        self.embedding_engine = embedding_engine
        self.database_name = vector_db_name or database_name
        self.api_key = (
            api_key
            or vector_db_key
            or os.getenv("TURBOPUFFER_API_KEY")
            or os.getenv("VECTOR_DB_KEY")
            or ""
        )
        self.url = (
            url
            or vector_db_url
            or os.getenv("TURBOPUFFER_REGION")
            or os.getenv("VECTOR_DB_URL")
            or "gcp-us-central1"
        )
        self.VECTOR_DB_LOCK = asyncio.Lock()
        self._client: turbopuffer.Turbopuffer | None = None

    def _get_client(self) -> turbopuffer.Turbopuffer:
        if self._client is None:
            kwargs: dict[str, Any] = {}
            if self.api_key:
                kwargs["api_key"] = self.api_key
            if self.url:
                kwargs["region"] = self.url
            self._client = turbopuffer.Turbopuffer(**kwargs)
        return self._client

    def _namespace_name(self, collection_name: str) -> str:
        return f"{self.database_name}_{collection_name}"

    def _get_namespace(self, collection_name: str):
        return self._get_client().namespace(self._namespace_name(collection_name))

    async def create_database_if_missing(self) -> None:
        """No-op — Turbopuffer namespaces are created on first write."""

    async def drop_database(self) -> None:
        """No-op — per-dataset cleanup is ``prune()`` (namespace delete)."""

    async def embed_data(self, data: list[str]) -> list[list[float]]:
        return await self.embedding_engine.embed_text(data)

    async def has_collection(self, collection_name: str) -> bool:
        try:
            ns = self._get_namespace(collection_name)
            return bool(await asyncio.to_thread(ns.exists))
        except Exception:  # noqa: BLE001
            return False

    async def create_collection(
        self,
        collection_name: str,
        payload_schema: Any = None,
    ) -> None:
        # Turbopuffer namespaces are created implicitly on first write.
        return None

    async def _fetch_belongs_to_set(
        self, collection_name: str, ids: list[str]
    ) -> dict[str, list[str]]:
        """Return ``{id: belongs_to_set}`` for existing rows (best-effort)."""
        if not ids:
            return {}
        results = await self.retrieve(collection_name, ids)
        out: dict[str, list[str]] = {}
        for row in results:
            payload = row.payload or {}
            tags = list(payload.get("belongs_to_set") or [])
            if tags:
                out[str(row.id)] = tags
        return out

    async def create_data_points(self, collection_name: str, data_points: list[DataPoint]) -> None:
        if not data_points:
            return

        existed = await self.has_collection(collection_name)
        ns = self._get_namespace(collection_name)

        data_vectors = await self.embed_data(
            [DataPoint.get_embeddable_data(data_point) for data_point in data_points]
        )

        incoming_ids = [str(data_point.id) for data_point in data_points]
        existing_belongs_to_set = (
            await self._fetch_belongs_to_set(collection_name, incoming_ids) if existed else {}
        )

        rows_by_id: dict[str, dict[str, Any]] = {}
        for i, data_point in enumerate(data_points):
            index_fields = data_point.metadata.get("index_fields", ["text"]) or ["text"]
            dp_id = str(data_point.id)
            incoming_tags = list(getattr(data_point, "belongs_to_set", None) or [])
            prior_tags = existing_belongs_to_set.get(dp_id, [])
            batch_tags = (rows_by_id.get(dp_id) or {}).get("belongs_to_set", [])
            merged_tags = list(dict.fromkeys(prior_tags + batch_tags + incoming_tags))

            payload = data_point.model_dump()
            for key, value in list(payload.items()):
                payload[key] = _serialize_value(value)
            payload = _truncate_large_values(payload)
            payload["belongs_to_set"] = merged_tags

            rows_by_id[dp_id] = {
                "id": dp_id,
                "vector": _coerce_vector(data_vectors[i]),
                "database_name": self.database_name,
                **payload,
            }

        rows = list(rows_by_id.values())
        write_schema = _build_write_schema(data_points, rows)

        try:
            await asyncio.to_thread(
                ns.write,
                upsert_rows=rows,
                distance_metric="cosine_distance",
                schema=write_schema,
            )
        except Exception as error:
            error_msg = str(error)
            if "not found" in error_msg.lower():
                raise CollectionNotFoundError(
                    message=f"Collection {collection_name} not found!"
                ) from error
            logger.error("Error uploading data points to Turbopuffer: %s", error_msg)
            raise

    async def create_vector_index(self, index_name: str, index_property_name: str) -> None:
        await self.create_collection(f"{index_name}_{index_property_name}")

    async def index_data_points(
        self,
        index_name: str,
        index_property_name: str,
        data_points: list[DataPoint],
    ) -> None:
        await self.create_data_points(
            f"{index_name}_{index_property_name}",
            [
                IndexSchema(
                    id=data_point.id,
                    text=getattr(data_point, data_point.metadata["index_fields"][0]),
                    belongs_to_set=list(getattr(data_point, "belongs_to_set", None) or []),
                )
                for data_point in data_points
            ],
        )

    async def retrieve(self, collection_name: str, data_point_ids: list[str]):
        if not await self.has_collection(collection_name):
            return []

        ns = self._get_namespace(collection_name)
        str_ids = [str(id_) for id_ in data_point_ids]

        try:
            response = await asyncio.to_thread(
                ns.query,
                filters=("Or", tuple(("id", "Eq", id_) for id_ in str_ids)),
                top_k=len(str_ids),
                include_attributes=True,
            )
            results = []
            for row in response.rows or []:
                payload = _row_payload(row)
                results.append(
                    ScoredResult(
                        id=parse_id(str(getattr(row, "id", payload.get("id")))),
                        payload=payload,
                        score=0,
                    )
                )
            return results
        except Exception as exc:  # noqa: BLE001
            logger.error("Error retrieving data points from Turbopuffer: %s", exc)
            return []

    async def search(
        self,
        collection_name: str,
        query_text: str | None = None,
        query_vector: list[float] | None = None,
        limit: int | None = 15,
        with_vector: bool = False,
        include_payload: bool = False,
        node_name: Optional[List[str]] = None,
        node_name_filter_operator: str = "OR",
    ) -> list[ScoredResult]:
        if query_text is None and query_vector is None:
            raise MissingQueryParameterError()

        if not await self.has_collection(collection_name):
            return []

        if query_vector is None:
            query_vector = (await self.embed_data([query_text]))[0]
        query_vector = _coerce_vector(query_vector)

        if limit is None:
            limit = 100
        if limit == 0:
            return []

        ns = self._get_namespace(collection_name)
        filters = _nodeset_filter(
            self.database_name, node_name, node_name_filter_operator
        )

        try:
            query_kwargs: dict[str, Any] = {
                "rank_by": ("vector", "ANN", query_vector),
                "top_k": limit,
                "filters": filters,
            }
            if include_payload or with_vector:
                query_kwargs["include_attributes"] = True

            response = await asyncio.to_thread(ns.query, **query_kwargs)
            rows = response.rows or []
            if not rows:
                return []

            distances = [_row_dist(row) for row in rows]
            min_dist = min(distances)
            max_dist = max(distances)
            if max_dist == min_dist:
                normalized = [0.0] * len(distances)
            else:
                normalized = [(d - min_dist) / (max_dist - min_dist) for d in distances]

            scored_results: list[ScoredResult] = []
            for i, row in enumerate(rows):
                payload = None
                if include_payload or with_vector:
                    payload = _row_payload(row, include_vector=with_vector)
                scored_results.append(
                    ScoredResult(
                        id=parse_id(str(getattr(row, "id", ""))),
                        payload=payload,
                        score=normalized[i],
                    )
                )
            return scored_results
        except Exception as exc:  # noqa: BLE001
            logger.error("Error in Turbopuffer search: %s", exc, exc_info=True)
            return []

    async def batch_search(
        self,
        collection_name: str,
        query_texts: list[str],
        limit: int | None = None,
        with_vectors: bool = False,
        include_payload: bool = False,
        node_name: Optional[List[str]] = None,
        node_name_filter_operator: str = "OR",
    ) -> list[list[ScoredResult]]:
        if not query_texts:
            return []

        all_results: list[list[ScoredResult]] = []
        for query_text in query_texts:
            results = await self.search(
                collection_name=collection_name,
                query_text=query_text,
                limit=limit,
                with_vector=with_vectors,
                include_payload=include_payload,
                node_name=node_name,
                node_name_filter_operator=node_name_filter_operator,
            )
            all_results.append(results)
        return all_results

    async def delete_data_points(self, collection_name: str, data_point_ids: list[str]) -> None:
        if not await self.has_collection(collection_name):
            return

        ns = self._get_namespace(collection_name)
        str_ids = [str(id_) for id_ in data_point_ids]

        try:
            await asyncio.to_thread(ns.write, deletes=str_ids)
        except Exception as exc:  # noqa: BLE001
            logger.error("Error deleting data points from Turbopuffer: %s", exc)
            raise

    async def _list_namespaces_with_prefix(self) -> list[str]:
        client = self._get_client()
        prefix = f"{self.database_name}_"
        names: list[str] = []
        page = await asyncio.to_thread(client.namespaces, prefix=prefix)
        while True:
            for ns_info in page.namespaces:
                ns_name = ns_info.id
                if ns_name.startswith(prefix):
                    names.append(ns_name)
            if not page.has_next_page():
                break
            page = await asyncio.to_thread(page.get_next_page)
        return names

    async def prune(self) -> None:
        client = self._get_client()
        try:
            ns_names = await self._list_namespaces_with_prefix()
            for ns_name in ns_names:
                ns = client.namespace(ns_name)
                await asyncio.to_thread(ns.delete_all)
        except Exception as exc:  # noqa: BLE001
            logger.error("Error pruning Turbopuffer namespaces: %s", exc)
            raise

    async def get_collection_names(self) -> list[str]:
        prefix = f"{self.database_name}_"
        prefix_len = len(prefix)
        try:
            ns_names = await self._list_namespaces_with_prefix()
            return [name[prefix_len:] for name in ns_names]
        except Exception as exc:  # noqa: BLE001
            logger.error("Error listing Turbopuffer namespaces: %s", exc)
            return []
