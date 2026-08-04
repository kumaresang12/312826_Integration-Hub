"""Ask AI query router — auto-resolves collection_id / app_id from a query.

When a caller omits ``collection_id`` (and/or ``app_id``), Integration Hub must
decide which Enterprise Memory collection and app (nodeset) to search based only
on the user's ``query``. Resolution uses a two-tier cache in front of the LLM:

1. **Query cache** (Redis + redisvl, semantic): a previously resolved query
   embedding that is semantically close short-circuits the lookup and returns the
   cached ``(collection_id, app_id)`` mapping.
2. **Collection cache** (Redis hash): a cached snapshot of the EM collections
   catalog (id, name, description, ``app_ids``). On a query-cache miss the LLM
   picks the best collection + app from this catalog. When the collection cache
   is empty, the live List Collections API is called and the cache is hydrated.

Design contract:
    * Caller-supplied values always win — resolution only fills in what's
      missing.
    * A total failure to resolve a collection degrades gracefully: the router
      returns ``(None, None)`` so the caller can answer LLM-only (no context).
    * If no app clearly applies, ``app_id`` is left ``None`` and the whole
      collection is searched.
    * Both caches are best-effort — any Redis/embedding error falls back to live
      LLM routing without raising.
"""

from __future__ import annotations

import hashlib
import logging
import time
from array import array
from dataclasses import dataclass
from typing import Any

import httpx

from askai_service.config import (
    get_askai_cache_config,
    get_em_config,
    get_query_router_config,
)
from askai_service.services.collection_cache import CollectionCache
from askai_service.services.em_catalog_client import (
    EmCollection,
    EnterpriseMemoryCatalogClient,
)
from askai_service.util.llm_config import resolve_litellm_config, resolve_model

logger = logging.getLogger(__name__)

_NONE_TOKEN = "NONE"

# redisvl / redis are optional — the router degrades to live LLM routing when
# they are unavailable.
try:  # pragma: no cover - import guard
    import redis as _redis_mod

    from redisvl.index import SearchIndex as _SearchIndex
    from redisvl.query import VectorRangeQuery as _VectorRangeQuery
    from redisvl.query.filter import Tag as _Tag
    from redisvl.schema import IndexSchema as _IndexSchema

    _REDIS_OK = True
    _REDIS_IMPORT_ERROR = ""
except Exception as exc:  # noqa: BLE001 - optional dependency
    _redis_mod = None  # type: ignore[assignment]
    _SearchIndex = None  # type: ignore[assignment]
    _VectorRangeQuery = None  # type: ignore[assignment]
    _Tag = None  # type: ignore[assignment]
    _IndexSchema = None  # type: ignore[assignment]
    _REDIS_OK = False
    _REDIS_IMPORT_ERROR = str(exc)


def _reuse_vectorizer():
    """Return the shared LiteLLM vectorizer class (imported lazily)."""
    from reinvention_ai_integration_hub.services.redis_llm_cache_service import (
        LiteLLMTextVectorizer,
    )

    return LiteLLMTextVectorizer


@dataclass
class QueryRouteDecision:
    """Outcome of a query-routing resolution."""

    collection_id: str | None = None
    app_id: str | None = None
    source: str = "none"  # caller | query_cache | collection_cache | llm | none
    collection_name: str | None = None

    @property
    def resolved(self) -> bool:
        return bool(self.collection_id)


def _vector_to_bytes(vector: list[float]) -> bytes:
    return array("f", [float(v) for v in vector]).tobytes()


class QueryRouter:
    """Resolves ``(collection_id, app_id)`` for an Ask AI query."""

    def __init__(
        self,
        catalog_client: EnterpriseMemoryCatalogClient | None = None,
        router_config: dict[str, Any] | None = None,
        cache_config: dict[str, Any] | None = None,
        collection_cache: CollectionCache | None = None,
    ) -> None:
        self._catalog = catalog_client or EnterpriseMemoryCatalogClient()
        cfg = router_config or get_query_router_config()
        self._enabled = bool(cfg.get("enabled", True))

        llm_cfg = cfg.get("llm", {}) or {}
        self._llm_model = llm_cfg.get("model")
        self._llm_max_tokens = int(llm_cfg.get("max_tokens", 200))
        self._llm_temperature = float(llm_cfg.get("temperature", 0.0))

        # Cache settings live in a dedicated config, separate from the context
        # config. It holds both the semantic query cache (embedding model name +
        # similarity threshold) and the collection catalog cache.
        cache_root = cache_config or get_askai_cache_config()
        cache_cfg = cache_root.get("askai_query_cache", {}) or {}
        self._cache_enabled = bool(cache_cfg.get("enabled", True)) and _REDIS_OK
        self._index_name = str(cache_cfg.get("index_name", "askai_queryroute"))
        self._key_prefix = str(cache_cfg.get("key_prefix", "askai:queryroute"))
        similarity = float(cache_cfg.get("similarity_threshold", 0.92))
        # redisvl uses distance (cosine): distance = 1 - similarity.
        self._distance_threshold = max(0.0, 1.0 - similarity)
        self._ttl_seconds = int(cache_cfg.get("ttl_seconds", 604800))
        self._min_query_len = int(cache_cfg.get("min_query_len", 4))
        self._embedding_model = str(cache_cfg.get("embedding_model", ""))
        self._embedding_timeout = int(cache_cfg.get("embedding_timeout_seconds", 10))
        self._redis_url = str(get_em_config().get("redis_url", "")) or _default_redis_url()

        # Collection catalog cache (Redis hash snapshot of the collections API).
        coll_cfg = cache_root.get("askai_collection_cache", {}) or {}
        self._collection_cache = collection_cache or CollectionCache(
            redis_url=self._redis_url,
            key_prefix=str(coll_cfg.get("key_prefix", "askai:emcollection")),
            ttl_seconds=int(coll_cfg.get("ttl_seconds", self._ttl_seconds)),
            enabled=bool(coll_cfg.get("enabled", True)),
        )

        self._vectorizer: Any | None = None
        self._index: Any | None = None
        self._index_ready = False

        if not _REDIS_OK and cache_cfg.get("enabled", True):
            logger.warning(
                "[ASKAI_ROUTER] semantic cache disabled — redis/redisvl unavailable: %s",
                _REDIS_IMPORT_ERROR or "unknown import error",
            )

    # ------------------------------------------------------------------ #
    # Public API
    # ------------------------------------------------------------------ #
    async def resolve(
        self,
        query: str,
        tenant_id: str,
        subject_token: str | None = None,
        collection_id: str | None = None,
        app_id: str | None = None,
        trace_id: str | None = None,
        transaction_id: str | None = None,
        product_caller: str | None = None,
    ) -> QueryRouteDecision:
        """Resolve the collection/nodeset to search for ``query``.

        Caller-supplied ``collection_id``/``app_id`` take precedence; only the
        missing pieces are resolved. Never raises — resolution failures return a
        decision with ``collection_id=None`` so the caller can answer LLM-only.
        """
        collection_id = (collection_id or "").strip() or None
        app_id = (app_id or "").strip() or None

        # Fast path — nothing to resolve.
        if collection_id and app_id:
            return QueryRouteDecision(collection_id, app_id, "caller")

        if not self._enabled:
            return QueryRouteDecision(collection_id, app_id, "caller")

        try:
            # Caller pinned the collection: only the app may be missing.
            if collection_id:
                collections = await self._get_catalog(
                    tenant_id, subject_token, trace_id, transaction_id, product_caller
                )
                collection = self._find_collection(collections, collection_id)
                resolved_app = app_id
                if resolved_app is None and collection is not None:
                    resolved_app = await self._pick_app(query, collection, tenant_id)
                return QueryRouteDecision(
                    collection_id,
                    resolved_app,
                    "caller",
                    collection.name if collection is not None else None,
                )

            # No collection — tier 1: semantic query cache.
            cached = self._cache_lookup(query, tenant_id)
            if cached is not None:
                cached_collection, cached_app, cached_name = cached
                final_app = app_id if app_id is not None else cached_app
                logger.info(
                    "[ASKAI_ROUTER] query cache hit — collection=%s app_id=%s",
                    cached_collection,
                    final_app or "-",
                )
                return QueryRouteDecision(
                    cached_collection, final_app, "query_cache", cached_name
                )

            # Tier 2/3: collection cache (or live catalog) + LLM routing.
            collections = await self._get_catalog(
                tenant_id, subject_token, trace_id, transaction_id, product_caller
            )
            collection = await self._pick_collection(query, collections, tenant_id)
            if collection is None:
                logger.error(
                    "[ASKAI_ROUTER] unable to resolve a collection for query=%r "
                    "— degrading to LLM-only answer",
                    query,
                )
                return QueryRouteDecision(None, None, "none")

            resolved_app = (
                app_id
                if app_id is not None
                else await self._pick_app(query, collection, tenant_id)
            )
            self._cache_store(
                query, tenant_id, collection.id, resolved_app, collection.name
            )
            return QueryRouteDecision(
                collection.id, resolved_app, "llm", collection.name
            )
        except Exception as exc:  # noqa: BLE001 — never break the answer flow
            logger.error(
                "[ASKAI_ROUTER] resolution failed for query=%r — %r", query, exc,
                exc_info=True,
            )
            return QueryRouteDecision(collection_id, app_id, "none")

    async def _get_catalog(
        self,
        tenant_id: str,
        subject_token: str | None,
        trace_id: str | None,
        transaction_id: str | None,
        product_caller: str | None,
    ) -> list[EmCollection]:
        """Return the collections catalog, cache-first then live API.

        On a collection-cache miss the live List Collections API is called and
        the result is used to hydrate the cache for subsequent queries.
        """
        cached = self._collection_cache.get(tenant_id)
        if cached is not None:
            return cached

        collections = await self._catalog.list_collections(
            tenant_id, subject_token, trace_id, transaction_id, product_caller
        )
        if collections:
            self._collection_cache.set(tenant_id, collections)
        return collections

    @staticmethod
    def _find_collection(
        collections: list[EmCollection], collection_id: str
    ) -> EmCollection | None:
        for collection in collections:
            if collection.id == collection_id:
                return collection
        return None

    def invalidate(self) -> int:
        """Flush all cached routing state. Returns total keys removed.

        Clears both the semantic query→route cache and the collection catalog
        cache. Only this router's namespaces are touched — the shared LLM
        response cache is never affected.
        """
        removed = self._collection_cache.clear()
        if not self._cache_enabled:
            return removed
        client = self._redis_client()
        if client is None:
            return removed
        try:
            pattern = f"{self._index_name}:*"
            for key in client.scan_iter(match=pattern, count=500):
                client.delete(key)
                removed += 1
            logger.info(
                "[ASKAI_ROUTER] invalidated %d cached routing key(s) (query + "
                "collection caches)",
                removed,
            )
        except Exception as exc:  # noqa: BLE001
            logger.error("[ASKAI_ROUTER] cache invalidation failed — %r", exc)
        return removed

    # ------------------------------------------------------------------ #
    # LLM routing (over the cached / live catalog)
    # ------------------------------------------------------------------ #
    async def _pick_collection(
        self,
        query: str,
        collections: list[EmCollection],
        tenant_id: str,
    ) -> EmCollection | None:
        """LLM-pick the best collection from the catalog."""
        if not collections:
            return None
        if len(collections) == 1:
            return collections[0]

        prompt = _build_collection_prompt(query, collections)
        choice = await self._ask_llm(prompt, tenant_id)
        if not choice:
            return None
        for collection in collections:
            if choice == collection.id:
                return collection
        # Match on name as a fallback (LLM may echo the name).
        for collection in collections:
            if choice.lower() == collection.name.lower():
                return collection
        return None

    async def _pick_app(
        self,
        query: str,
        collection: EmCollection,
        tenant_id: str,
    ) -> str | None:
        """LLM-pick the best app_id from a collection's inline ``app_ids``."""
        app_ids = list(collection.app_ids)
        if not app_ids:
            return None
        if len(app_ids) == 1:
            return app_ids[0]

        prompt = _build_app_prompt(query, collection, app_ids)
        choice = await self._ask_llm(prompt, tenant_id)
        if not choice or choice.upper() == _NONE_TOKEN:
            return None
        if choice in app_ids:
            return choice
        for app in app_ids:
            if choice.lower() == app.lower():
                return app
        return None

    async def _ask_llm(self, prompt: str, tenant_id: str) -> str | None:
        """Send a single-shot, non-streaming routing prompt to the LLM proxy."""
        tenant_config = _load_tenant_config(tenant_id)
        litellm_url, api_key = resolve_litellm_config(tenant_config)
        model = resolve_model(tenant_config, self._llm_model)
        url = f"{litellm_url}/chat/completions"
        payload = {
            "model": model,
            "messages": [
                {"role": "system", "content": _ROUTER_SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
            "max_tokens": self._llm_max_tokens,
            "temperature": self._llm_temperature,
            "stream": False,
        }
        headers = {"Content-Type": "application/json"}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"

        try:
            async with httpx.AsyncClient(timeout=httpx.Timeout(30.0, connect=10.0)) as client:
                resp = await client.post(url, json=payload, headers=headers)
                if resp.status_code != 200:
                    logger.warning(
                        "[ASKAI_ROUTER] LLM proxy status=%s: %s",
                        resp.status_code,
                        resp.text[:200],
                    )
                    return None
                body = resp.json()
        except Exception as exc:  # noqa: BLE001
            logger.error("[ASKAI_ROUTER] LLM routing call failed — %r", exc)
            return None

        try:
            content = body["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError):
            return None
        return _clean_choice(content)

    # ------------------------------------------------------------------ #
    # Semantic cache
    # ------------------------------------------------------------------ #
    def _cache_lookup(
        self, query: str, tenant_id: str
    ) -> tuple[str, str | None, str | None] | None:
        if not self._cache_enabled or len(query.strip()) < self._min_query_len:
            return None
        index = self._get_index()
        if index is None:
            return None
        try:
            vector = self._embed(query)
            if not vector:
                return None
            flt = _Tag("tenant_id") == tenant_id
            vquery = _VectorRangeQuery(
                vector=vector,
                vector_field_name="query_vector",
                filter_expression=flt,
                distance_threshold=self._distance_threshold,
                num_results=1,
                return_fields=[
                    "collection_id",
                    "collection_name",
                    "app_id",
                    "tenant_id",
                ],
            )
            results = index.query(vquery)
        except Exception as exc:  # noqa: BLE001 — cache is best-effort
            logger.warning("[ASKAI_ROUTER] cache lookup failed — %r", exc)
            return None

        if not results:
            return None
        row = results[0]
        collection_id = str(row.get("collection_id") or "").strip()
        if not collection_id:
            return None
        app_id = str(row.get("app_id") or "").strip() or None
        collection_name = str(row.get("collection_name") or "").strip() or None
        return collection_id, app_id, collection_name

    def _cache_store(
        self,
        query: str,
        tenant_id: str,
        collection_id: str,
        app_id: str | None,
        collection_name: str | None = None,
    ) -> None:
        if not self._cache_enabled or len(query.strip()) < self._min_query_len:
            return
        index = self._get_index()
        if index is None:
            return
        try:
            vector = self._embed(query)
            if not vector:
                return
            now = int(time.time())
            entry_id = hashlib.sha256(
                f"{tenant_id}|{query}".encode("utf-8")
            ).hexdigest()
            entry = {
                "entry_id": entry_id,
                "tenant_id": tenant_id,
                "query": query,
                "collection_id": collection_id,
                "collection_name": collection_name or "",
                "app_id": app_id or "",
                "created_at": now,
                "query_vector": _vector_to_bytes(vector),
            }
            ttl = self._ttl_seconds if self._ttl_seconds > 0 else None
            index.load([entry], id_field="entry_id", ttl=ttl)
            logger.info(
                "[ASKAI_ROUTER] cached route — collection=%s app_id=%s ttl=%ss",
                collection_id,
                app_id or "-",
                self._ttl_seconds,
            )
        except Exception as exc:  # noqa: BLE001
            logger.warning("[ASKAI_ROUTER] cache store failed — %r", exc)

    def _embed(self, text: str) -> list[float] | None:
        vectorizer = self._get_vectorizer()
        if vectorizer is None:
            return None
        try:
            return vectorizer.embed(text)
        except Exception as exc:  # noqa: BLE001
            logger.warning("[ASKAI_ROUTER] embedding failed — %r", exc)
            return None

    def _get_vectorizer(self) -> Any | None:
        if self._vectorizer is not None:
            return self._vectorizer
        if not self._cache_enabled:
            return None
        try:
            litellm_url, api_key = resolve_litellm_config(None)
            vectorizer_cls = _reuse_vectorizer()
            self._vectorizer = vectorizer_cls(
                model=self._embedding_model or "openai_text_embedding_ada_002",
                proxy_url=litellm_url,
                api_key=api_key,
                timeout_seconds=self._embedding_timeout,
            )
        except Exception as exc:  # noqa: BLE001
            logger.warning("[ASKAI_ROUTER] vectorizer init failed — %r", exc)
            self._cache_enabled = False
            return None
        return self._vectorizer

    def _get_index(self) -> Any | None:
        if self._index_ready:
            return self._index
        if not self._cache_enabled:
            return None
        vectorizer = self._get_vectorizer()
        if vectorizer is None:
            return None
        try:
            dims = vectorizer.ensure_dims()
            schema = _IndexSchema.from_dict(self._schema_dict(dims))
            index = _SearchIndex(schema=schema, redis_url=self._redis_url)
            index.create(overwrite=False, drop=False)
            self._index = index
            self._index_ready = True
            logger.info(
                "[ASKAI_ROUTER] semantic index ready name=%s dims=%s",
                self._index_name,
                dims,
            )
        except Exception as exc:  # noqa: BLE001
            logger.warning("[ASKAI_ROUTER] semantic index init failed — %r", exc)
            self._cache_enabled = False
            self._index_ready = True
            self._index = None
        return self._index

    def _redis_client(self) -> Any | None:
        if _redis_mod is None:
            return None
        try:
            return _redis_mod.from_url(self._redis_url, decode_responses=True)
        except Exception as exc:  # noqa: BLE001
            logger.warning("[ASKAI_ROUTER] redis client init failed — %r", exc)
            return None

    def _schema_dict(self, dims: int) -> dict[str, Any]:
        return {
            "index": {
                "name": self._index_name,
                "prefix": self._index_name,
                "storage_type": "hash",
            },
            "fields": [
                {"name": "entry_id", "type": "tag"},
                {"name": "tenant_id", "type": "tag"},
                {"name": "collection_id", "type": "tag"},
                {"name": "collection_name", "type": "tag"},
                {"name": "app_id", "type": "tag"},
                {"name": "query", "type": "text"},
                {"name": "created_at", "type": "numeric"},
                {
                    "name": "query_vector",
                    "type": "vector",
                    "attrs": {
                        "dims": dims,
                        "datatype": "float32",
                        "distance_metric": "cosine",
                        "algorithm": "flat",
                    },
                },
            ],
        }


def _default_redis_url() -> str:
    import os

    return os.getenv("REDIS_URL", "redis://redis:6379/0")


def _load_tenant_config(tenant_id: str) -> Any | None:
    try:
        from repositories.tenant_config_repository import TenantConfigRepository

        return TenantConfigRepository().get_tenant_config(tenant_id)
    except Exception:  # noqa: BLE001 — degrade to env-based config
        return None


def _clean_choice(content: Any) -> str | None:
    if not isinstance(content, str):
        return None
    text = content.strip()
    if not text:
        return None
    # The model may wrap the answer in quotes/backticks or add trailing text.
    text = text.strip("`").strip()
    # Keep only the first line/token.
    first = text.splitlines()[0].strip().strip('"').strip("'").strip()
    return first or None


_ROUTER_SYSTEM_PROMPT = (
    "You are a routing classifier for an enterprise knowledge assistant. "
    "You are given a user query and a list of candidate options. "
    "Respond with ONLY the exact identifier of the single best option and "
    "nothing else. Do not explain. If none of the options is a good match, "
    f"respond with exactly {_NONE_TOKEN}."
)


def _build_collection_prompt(query: str, collections: list[EmCollection]) -> str:
    lines = ["User query:", query, "", "Candidate collections (id — name: description):"]
    for c in collections:
        desc = (c.description or "").strip().replace("\n", " ")
        lines.append(f"- {c.id} — {c.name}: {desc[:200]}")
    lines.append("")
    lines.append("Return the id of the single most relevant collection.")
    return "\n".join(lines)


def _build_app_prompt(
    query: str, collection: EmCollection, app_ids: list[str]
) -> str:
    lines = [
        "User query:",
        query,
        "",
        f"Collection: {collection.name or collection.id}",
        "",
        "Candidate apps (app_id):",
    ]
    for app in app_ids:
        lines.append(f"- {app}")
    lines.append("")
    lines.append(
        "Return the app_id of the single most relevant app, or "
        f"{_NONE_TOKEN} to search the whole collection."
    )
    return "\n".join(lines)

