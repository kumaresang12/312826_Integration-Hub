"""Milvus vector-store adapter over the **RESTful API** (cognee 1.1).

Why a REST adapter in addition to the gRPC one
=============================================

``milvus_adapter.py`` uses ``pymilvus`` (gRPC). gRPC needs a raw HTTP/2
socket end-to-end, which some network paths can't provide — notably a
Microsoft Dev Tunnels *web-forwarding* URL (HTTP/1.1 L7 relay), where the
first gRPC RPC comes back malformed and pymilvus reports ``UNIMPLEMENTED``.
Milvus's RESTful API (``/v2/vectordb/*``) is plain HTTP and traverses such
tunnels fine.

So this adapter speaks the same Milvus server over HTTP via ``httpx``
(already a cognee dependency — no extra install). Pick the transport with
``MILVUS_TRANSPORT`` (see ``run_upstream_cognee.py``):

* ``grpc`` (default) -> ``milvus_adapter.MilvusAdapter``   — cloud / prod
  (incl. Zilliz over TLS), fastest.
* ``rest``           -> ``milvus_rest_adapter.MilvusRestAdapter`` — local
  testing through an HTTP-only tunnel.

Both register under provider ``milvus`` and share the constructor the
cognee factory calls: ``(url, api_key, embedding_engine, database_name)``.

Server-contract notes (verified against Milvus 2.x REST v2)
==========================================================
* Envelope is ``{"code": 0, "data": ...}``; ``code != 0`` is an error.
* ``/entities/search`` returns ``distance`` = **cosine similarity**
  (1.0 = identical). cognee/LanceDB treat ``score`` as a *distance*
  (lower = closer), so we store ``score = 1 - similarity``.
* ``metadata`` (JSON field) is returned as a **JSON string**, so it's
  parsed back into a dict on read.

Per-dataset isolation (ENABLE_BACKEND_ACCESS_CONTROL)
====================================================
The ``database_name`` cognee passes is the dataset token (``ds_<uuid>``).
``MILVUS_DATASET_ISOLATION`` (see ``_milvus_isolation.NamingStrategy``) chooses
how it maps onto Milvus:

* ``collection`` (default) - one shared database (``MILVUS_DATABASE``, sent as
  ``dbName``); each dataset's collections are prefixed ``ds_<uuid>__``.
* ``database`` - each dataset gets its own database ``ds_<uuid>`` (``dbName``).

Either way data is isolated per dataset; collection mode avoids Milvus's
max-database cap.

NodeSet filtering (same as the gRPC adapter)
===========================================
* NodeSet (``node_name`` / ``belongs_to_set``) sub-filtering *within* a dataset
  IS supported: the schema carries a ``belongs_to_set`` ``Array<VarChar>``
  field (from ``DataPoint.belongs_to_set``, unioned across re-cognify) and
  ``search`` translates ``node_name`` into an ``array_contains_any`` (OR) /
  ``array_contains_all`` (AND) ``filter`` expression.
* Inserts are HTTP round-trips (one ``/entities/upsert`` per batch); fine
  for testing, slower than gRPC for large cognify runs.
"""

from __future__ import annotations

import asyncio
import json
from typing import Any, List, Optional
from uuid import UUID

import httpx

from cognee.infrastructure.databases.exceptions import MissingQueryParameterError
from cognee.infrastructure.databases.vector.embeddings.EmbeddingEngine import (
    EmbeddingEngine,
)
from cognee.infrastructure.databases.vector.models.ScoredResult import ScoredResult
from cognee.infrastructure.engine import DataPoint
from cognee.infrastructure.engine.utils import parse_id
from cognee.shared.logging_utils import get_logger

from upstream_ext._milvus_isolation import NamingStrategy
from upstream_ext._milvus_nodeset import (
    BELONGS_TO_SET_MAX_CAPACITY,
    BELONGS_TO_SET_MAX_LENGTH,
    belongs_to_set_filter as _belongs_to_set_filter,
)

logger = get_logger("MilvusRestAdapter")

# Inserts/searches are quick, but embedding-heavy cognify batches can make
# the upstream Milvus take a moment; keep a generous ceiling.
_HTTP_TIMEOUT = 120.0

# Resilience against idle-connection resets. Long CPU steps (e.g. Docling
# converting a PDF for 150+ s) leave pooled connections idle; a Dev Tunnels
# web-forwarding relay (or the remote host) then closes them, so the next
# request hits WinError 10054 (ConnectionResetError -> httpx.TransportError).
# Expire idle pooled connections *before* the tunnel does, and retry transport
# errors on a fresh connection. All Milvus ops here are effectively idempotent
# (has/list/create-if-missing/upsert/search/drop), so retrying POSTs is safe.
_HTTP_RETRIES = 3
_KEEPALIVE_EXPIRY = 30.0


class MilvusRestAdapter:
    """VectorDBInterface-compatible adapter backed by Milvus's REST API."""

    name = "MilvusREST"

    def __init__(
        self,
        url: str,
        api_key: str | None,
        embedding_engine: EmbeddingEngine,
        database_name: str = "default",
    ):
        # url may be "https://host" or "https://host/" — normalize to the
        # /v2/vectordb base the REST API lives under.
        base = url.rstrip("/")
        if not base.endswith("/v2/vectordb"):
            base = f"{base}/v2/vectordb"
        self.base_url = base
        self.api_key = api_key
        self.database_name = database_name
        # Resolves the effective Milvus database + physical collection names
        # for the active isolation mode (database vs collection prefix).
        self._naming = NamingStrategy(database_name)
        # Effective Milvus database (per-dataset db in database mode, shared db
        # in collection mode); sent as dbName on collection/entity requests.
        self._db = self._naming.effective_db
        self._db_ensured = False
        self.embedding_engine = embedding_engine
        self.VECTOR_DB_LOCK = asyncio.Lock()
        self._http: httpx.AsyncClient | None = None

    def _coll(self, name: str) -> str:
        """Logical (cognee-facing) name -> physical Milvus collection name."""
        return self._naming.collection(name)

    def _client(self) -> httpx.AsyncClient:
        if self._http is None:
            headers = {}
            if self.api_key:
                headers["Authorization"] = f"Bearer {self.api_key}"
            # Custom transport so connection limits (incl. keepalive_expiry)
            # and connect-time retries are honored.
            transport = httpx.AsyncHTTPTransport(
                retries=_HTTP_RETRIES,
                limits=httpx.Limits(
                    max_keepalive_connections=5,
                    keepalive_expiry=_KEEPALIVE_EXPIRY,
                ),
            )
            self._http = httpx.AsyncClient(
                base_url=self.base_url,
                headers=headers,
                timeout=_HTTP_TIMEOUT,
                transport=transport,
            )
        return self._http

    async def _reset_client(self) -> None:
        if self._http is not None:
            try:
                await self._http.aclose()
            except Exception:  # noqa: BLE001
                pass
            self._http = None

    async def _post(self, path: str, payload: dict[str, Any], with_db: bool = True) -> Any:
        """POST to a REST endpoint and unwrap the Milvus envelope.

        When ``with_db`` is True (collection/entity ops), ``dbName`` is added
        so the operation targets this adapter's effective database. Database
        admin endpoints (``/databases/*``) pass ``with_db=False`` and carry
        their own ``dbName``.

        Transport-level errors (e.g. an idle connection reset by the tunnel
        after a long CPU step) are retried on a fresh connection. HTTP status
        and Milvus envelope errors are NOT retried (they're real failures):
        a non-zero ``code`` raises RuntimeError so failures are loud rather
        than silently returning empty results.
        """
        if with_db and self._db != "default":
            payload = {**payload, "dbName": self._db}

        last_exc: Exception | None = None
        for attempt in range(_HTTP_RETRIES + 1):
            try:
                resp = await self._client().post(path, json=payload)
                resp.raise_for_status()
                body = resp.json()
                code = body.get("code")
                if code not in (0, 200):
                    raise RuntimeError(f"Milvus REST {path} failed (code={code}): {body}")
                return body.get("data")
            except (httpx.TransportError, httpx.RemoteProtocolError) as exc:
                # Connection reset / stale pooled socket: drop the client so the
                # next attempt dials a fresh connection.
                last_exc = exc
                logger.warning(
                    "Milvus REST %s transport error (attempt %d/%d): %s",
                    path,
                    attempt + 1,
                    _HTTP_RETRIES + 1,
                    exc,
                )
                await self._reset_client()
                if attempt < _HTTP_RETRIES:
                    await asyncio.sleep(min(2**attempt, 5))
        raise last_exc  # type: ignore[misc]

    async def _ensure_database(self) -> None:
        """Create this adapter's effective Milvus database on demand (idempotent).

        In database mode this is the per-dataset ``ds_<uuid>`` db; in collection
        mode it's the shared db (no-op for ``default``).
        """
        if self._db == "default" or self._db_ensured:
            return
        async with self.VECTOR_DB_LOCK:
            if self._db_ensured:
                return
            existing = await self._post("/databases/list", {}, with_db=False) or []
            if self._db not in existing:
                try:
                    await self._post(
                        "/databases/create", {"dbName": self._db}, with_db=False
                    )
                    logger.info("Created Milvus (REST) database: %s", self._db)
                except RuntimeError as exc:
                    # Tolerate a lost create race against a concurrent writer.
                    if "already exist" not in str(exc).lower():
                        raise
            self._db_ensured = True

    async def create_database_if_missing(self) -> None:
        """Ensure this adapter's effective Milvus database exists.

        Used by ``MilvusDatasetDatabaseHandler.create_dataset``.
        """
        await self._ensure_database()

    async def drop_database(self) -> None:
        """Drop this adapter's per-dataset Milvus database (collections first).

        Used by ``MilvusDatasetDatabaseHandler.delete_dataset``. No-op unless
        this instance manages a dedicated per-dataset database (database mode);
        in collection mode the database is shared, so per-dataset cleanup is
        done by ``prune`` dropping only this dataset's prefixed collections.
        """
        if not self._naming.manages_own_database:
            return
        try:
            names = await self._post("/collections/list", {}) or []
            for collection_name in names:
                await self._post("/collections/drop", {"collectionName": collection_name})
        except Exception as exc:  # noqa: BLE001
            logger.warning("Error dropping collections in db %s: %s", self._db, exc)
        try:
            await self._post("/databases/drop", {"dbName": self._db}, with_db=False)
            logger.info("Dropped Milvus (REST) database: %s", self._db)
        except RuntimeError as exc:
            if "not exist" not in str(exc).lower():
                raise
        self._db_ensured = False

    @staticmethod
    def _parse_metadata(value: Any) -> Any:
        # The JSON column round-trips as a string over REST.
        if isinstance(value, str):
            try:
                return json.loads(value)
            except (ValueError, TypeError):
                return value
        return value

    async def embed_data(self, data: list[str]) -> list[list[float]]:
        return await self.embedding_engine.embed_text(data)

    async def has_collection(self, collection_name: str) -> bool:
        try:
            data = await self._post(
                "/collections/has", {"collectionName": self._coll(collection_name)}
            )
        except Exception as exc:  # noqa: BLE001
            logger.error("Error checking collection %s: %s", collection_name, exc)
            return False
        return bool(data and data.get("has"))

    async def create_collection(
        self,
        collection_name: str,
        payload_schema: object | None = None,
    ) -> None:
        # Provision the effective database first (acquires the lock itself;
        # must happen before we hold the lock below to avoid re-entrancy).
        await self._ensure_database()
        async with self.VECTOR_DB_LOCK:
            if await self.has_collection(collection_name):
                return

            vector_dim = 1536
            if hasattr(self.embedding_engine, "get_vector_size"):
                vector_dim = self.embedding_engine.get_vector_size()

            physical = self._coll(collection_name)
            payload = {
                "collectionName": physical,
                "schema": {
                    "autoID": False,
                    "enableDynamicField": False,
                    "fields": [
                        {
                            "fieldName": "id",
                            "dataType": "VarChar",
                            "isPrimary": True,
                            "elementTypeParams": {"max_length": 65535},
                        },
                        {
                            "fieldName": "vector",
                            "dataType": "FloatVector",
                            "elementTypeParams": {"dim": int(vector_dim)},
                        },
                        {
                            "fieldName": "text",
                            "dataType": "VarChar",
                            "elementTypeParams": {"max_length": 65535},
                        },
                        {"fieldName": "metadata", "dataType": "JSON"},
                        # NodeSet membership (cognee ``DataPoint.belongs_to_set``)
                        # so search() can scope results to one app's node_set.
                        {
                            "fieldName": "belongs_to_set",
                            "dataType": "Array",
                            "elementDataType": "VarChar",
                            "elementTypeParams": {
                                "max_capacity": BELONGS_TO_SET_MAX_CAPACITY,
                                "max_length": BELONGS_TO_SET_MAX_LENGTH,
                            },
                        },
                    ],
                },
                # Creating the index inline makes Milvus auto-load the
                # collection, so it's searchable immediately after upsert.
                "indexParams": [
                    {
                        "fieldName": "vector",
                        "metricType": "COSINE",
                        "indexName": "vector",
                        "indexType": "AUTOINDEX",
                    }
                ],
            }
            try:
                await self._post("/collections/create", payload)
                logger.info("Created Milvus (REST) collection: %s", physical)
            except RuntimeError as exc:
                # Tolerate a lost create race against a concurrent writer.
                if "already exist" in str(exc).lower():
                    return
                raise

    async def create_data_points(
        self,
        collection_name: str,
        data_points: list[DataPoint],
    ) -> None:
        if not data_points:
            return

        existed = await self.has_collection(collection_name)
        if not existed:
            await self.create_collection(collection_name)

        data_vectors = await self.embed_data(
            [DataPoint.get_embeddable_data(data_point) for data_point in data_points]
        )

        # Union prior ``belongs_to_set`` tags so re-cognify accumulates rather
        # than overwrites them (upsert replaces the whole row). Skipped for a
        # freshly created collection (nothing to merge). Best-effort.
        incoming_ids = [str(data_point.id) for data_point in data_points]
        existing_belongs_to_set = (
            await self._fetch_belongs_to_set(collection_name, incoming_ids)
            if existed
            else {}
        )

        rows_by_id: dict[str, dict[str, Any]] = {}
        for data_point, embedding in zip(data_points, data_vectors, strict=False):
            index_fields = data_point.metadata.get("index_fields", ["text"]) or ["text"]
            dp_id = str(data_point.id)
            incoming_tags = list(getattr(data_point, "belongs_to_set", None) or [])
            prior_tags = existing_belongs_to_set.get(dp_id, [])
            batch_tags = (rows_by_id.get(dp_id) or {}).get("belongs_to_set", [])
            merged_tags = list(dict.fromkeys(prior_tags + batch_tags + incoming_tags))
            rows_by_id[dp_id] = {
                "id": dp_id,
                "vector": list(embedding),
                "text": getattr(data_point, index_fields[0], "") or "",
                "metadata": data_point.metadata,
                "belongs_to_set": merged_tags,
            }

        rows = list(rows_by_id.values())

        # upsert (not insert) keeps re-cognify idempotent on the VARCHAR PK.
        data = await self._post(
            "/entities/upsert",
            {"collectionName": self._coll(collection_name), "data": rows},
        )
        logger.info(
            "Upserted %s data points into Milvus (REST) collection: %s",
            (data or {}).get("upsertCount", len(rows)),
            self._coll(collection_name),
        )

    async def _fetch_belongs_to_set(
        self, collection_name: str, ids: list[str]
    ) -> dict[str, list[str]]:
        """Return ``{id: belongs_to_set}`` for existing rows (best-effort).

        Used to union NodeSet tags across re-cognify. Returns an empty mapping
        if the collection/field is absent or the lookup fails.
        """
        if not ids:
            return {}
        try:
            data = await self._post(
                "/entities/get",
                {
                    "collectionName": self._coll(collection_name),
                    "id": [str(i) for i in ids],
                    "outputFields": ["id", "belongs_to_set"],
                },
            )
        except Exception as exc:  # noqa: BLE001
            logger.debug("belongs_to_set merge lookup failed for %s: %s", collection_name, exc)
            return {}
        out: dict[str, list[str]] = {}
        for row in data or []:
            prior = list(row.get("belongs_to_set") or [])
            if prior:
                out[str(row.get("id"))] = prior
        return out

    async def create_vector_index(
        self,
        index_name: str,
        index_property_name: str = "vector",
    ) -> None:
        target = (
            index_name
            if index_property_name == "vector"
            else f"{index_name}_{index_property_name}"
        )
        # The index is created inline with the collection; just ensure it exists.
        if not await self.has_collection(target):
            await self.create_collection(target)

    async def index_data_points(
        self,
        index_name: str,
        index_property_name: str,
        data_points: list[DataPoint],
    ) -> None:
        await self.create_data_points(
            collection_name=f"{index_name}_{index_property_name}",
            data_points=data_points,
        )

    async def retrieve(self, collection_name: str, data_point_ids: list[str]):
        if not await self.has_collection(collection_name):
            return []

        data = await self._post(
            "/entities/get",
            {
                "collectionName": self._coll(collection_name),
                "id": [str(i) for i in data_point_ids],
                "outputFields": ["id", "text", "metadata"],
            },
        )
        return [
            ScoredResult(
                id=parse_id(row["id"]),
                payload={
                    "text": row.get("text"),
                    "metadata": self._parse_metadata(row.get("metadata")),
                },
                score=0,
            )
            for row in (data or [])
        ]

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
        **kwargs: object,
    ):
        if not await self.has_collection(collection_name):
            logger.warning("Collection %s not found, returning empty results", collection_name)
            return []

        if query_vector is not None:
            search_vector = list(query_vector)
        elif query_text is not None:
            search_vector = list((await self.embed_data([query_text]))[0])
        else:
            raise MissingQueryParameterError()

        if limit is not None and limit <= 0:
            return []

        output_fields = (
            ["id", "text", "metadata", "belongs_to_set"] if include_payload else ["id"]
        )
        if with_vector:
            output_fields.append("vector")

        payload = {
            "collectionName": self._coll(collection_name),
            "data": [search_vector],
            "annsField": "vector",
            "limit": limit if limit is not None else 16384,
            "outputFields": output_fields,
            "searchParams": {"metricType": "COSINE"},
        }
        filter_expr = _belongs_to_set_filter(node_name, node_name_filter_operator)
        if filter_expr:
            payload["filter"] = filter_expr
        data = await self._post("/entities/search", payload)
        return [self._to_scored_result(hit, include_payload, with_vector) for hit in (data or [])]

    async def batch_search(
        self,
        collection_name: str,
        query_texts: list[str],
        limit: int | None = None,
        with_vectors: bool = False,
        include_payload: bool = False,
        node_name: Optional[List[str]] = None,
        node_name_filter_operator: str = "OR",
        **kwargs: object,
    ):
        query_vectors = await self.embed_data(query_texts)
        return await asyncio.gather(
            *[
                self.search(
                    collection_name=collection_name,
                    query_vector=query_vector,
                    limit=limit,
                    with_vector=with_vectors,
                    include_payload=include_payload,
                    node_name=node_name,
                    node_name_filter_operator=node_name_filter_operator,
                )
                for query_vector in query_vectors
            ]
        )

    def _to_scored_result(self, hit: dict, include_payload: bool, with_vector: bool) -> ScoredResult:
        payload: dict[str, Any] = {}
        if include_payload:
            payload = {
                "text": hit.get("text"),
                "metadata": self._parse_metadata(hit.get("metadata")),
                "belongs_to_set": hit.get("belongs_to_set"),
            }
        if with_vector:
            payload["vector"] = hit.get("vector")
        # Milvus COSINE "distance" is similarity (1.0 = identical); convert to
        # a LanceDB-style distance so cognee's lower-is-closer scoring holds.
        similarity = float(hit.get("distance", 0.0))
        return ScoredResult(id=parse_id(hit["id"]), payload=payload, score=1.0 - similarity)

    async def delete_data_points(self, collection_name: str, data_point_ids: list[UUID | str]):
        if not await self.has_collection(collection_name):
            return
        ids = ", ".join(f'"{str(i)}"' for i in data_point_ids)
        await self._post(
            "/entities/delete",
            {"collectionName": self._coll(collection_name), "filter": f"id in [{ids}]"},
        )

    async def prune(self) -> None:
        """Drop collections owned by this instance.

        Database mode (or the global engine): drops every collection in the
        bound database. Collection mode, per-dataset: drops ONLY this dataset's
        ``ds_<uuid>__`` prefixed collections, never another tenant's.
        """
        names = await self._post("/collections/list", {}) or []
        for collection_name in names:
            if not self._naming.owns_collection(collection_name):
                continue
            await self._post("/collections/drop", {"collectionName": collection_name})

    async def close(self) -> None:
        if self._http is not None:
            await self._http.aclose()
            self._http = None
