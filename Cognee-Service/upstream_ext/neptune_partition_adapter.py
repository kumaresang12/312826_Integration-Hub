"""Partition-aware Amazon Neptune Analytics graph adapter (vendored).

Why this exists
===============
Neptune Analytics is a SINGLE managed graph resource (one ``g-...`` graph id) —
there are no per-tenant sub-databases. cognee's built-in Neptune adapter runs
every read as ``MATCH (n:COGNEE_NODE) ...`` with NO dataset filter, so under
``ENABLE_BACKEND_ACCESS_CONTROL=true`` all datasets co-mingle in one graph and
``/api/v1/visualize`` (and EM's graph stats) return EVERY dataset's nodes/edges.
Symptom: a collection with ONE PDF reports "9 docs · 1089 entities · 3637 edges"
— the whole shared graph.

This adapter adds the SAME logical per-dataset partitioning the vendored
``MemgraphAdapter`` uses: when ``GRAPH_DATASET_PARTITION`` is enabled, every
node/edge is stamped with a ``__partition__`` property (= the dataset's
``graph_database_name``, e.g. ``ds_<uuid>``) on write, and every read/delete
filters on it. Datasets then never see each other's data even though they share
one physical Neptune graph. Disabled (or no partition value) -> exact
pass-through to the parent (legacy shared-graph behaviour).

How it is wired
===============
* ``run_upstream_cognee.py`` registers this class via ``use_graph_adapter(
  "neptune_analytics", PartitionedNeptuneAnalyticsAdapter)``. cognee's graph
  factory checks the ``supported_databases`` registry BEFORE its built-in
  Neptune branch, so it constructs THIS class — and, crucially, the community
  path passes ``database_name=graph_database_name`` (the built-in branch does
  NOT). That is how the per-dataset partition value reaches the adapter.
* ``neptune_analytics_dataset_database_handler.py`` returns a DISTINCT
  ``graph_database_name = ds_<dataset_id>`` per dataset (same shared URL), which
  becomes the partition value here.

Known limitation (Neptune ``~id`` is globally unique)
====================================================
Neptune merges nodes on ``~id`` (a graph-wide unique node id). cognee reuses the
same content-hash id for the SAME entity across datasets, so a genuinely shared
entity physically collapses into ONE Neptune node and its ``__partition__`` is
last-writer-wins (attributed to whichever dataset cognified last). Documents,
chunks and summaries have unique ids per dataset, so they isolate perfectly;
only cross-dataset shared entities carry this caveat. This is inherent to
Neptune Analytics' single-graph model — a per-dataset-database backend
(Ladybug/Kuzu, Neo4j Aura) would avoid it. Vector isolation (Milvus) is
unaffected.
"""

from __future__ import annotations

import asyncio
import os
from typing import Any, Dict, List, Optional, Tuple, Type

from cognee.infrastructure.databases.hybrid.neptune_analytics.NeptuneAnalyticsAdapter import (
    NeptuneAnalyticsAdapter,
    NEPTUNE_ANALYTICS_ENDPOINT_URL,
)
from cognee.infrastructure.engine import DataPoint
from cognee.shared.logging_utils import get_logger

try:
    from cognee.infrastructure.databases.graph.neptune_driver.neptune_utils import (
        format_neptune_error,
    )
except Exception:  # pragma: no cover - fallback if upstream layout changes
    format_neptune_error = None  # type: ignore[assignment]

logger = get_logger("NeptunePartitionAdapter")

# Property stamped on every node/edge to tag its owning dataset, and the
# query parameter that carries the current partition value.
PARTITION_PROP = "__partition__"
PARTITION_PARAM = "partition_val"


def _escape_relationship_type(relationship_name: str) -> str:
    """Backtick-escape a Cypher relationship type.

    Relationship names produced by the LLM can contain characters that are
    illegal in an unquoted openCypher identifier (e.g. dots in
    ``highest_signal_at_16.5_percent``). Neptune Analytics rejects these with a
    ValidationException when the type is interpolated raw into the query. Wrap
    the type in backticks and double any internal backticks so it is always a
    valid quoted identifier.
    """
    return "`" + str(relationship_name).replace("`", "``") + "`"

_PARTITION_ENABLED = os.getenv("GRAPH_DATASET_PARTITION", "").strip().lower() in (
    "1",
    "true",
    "yes",
    "on",
)


def _graph_upsert_concurrency() -> int:
    """Max concurrent per-relationship edge upserts against Neptune Analytics.

    Neptune's blocking client call is offloaded to a thread (see ``query``
    override), so this many relationship-type UNWIND queries can be in flight
    at once. Tune with ``GRAPH_UPSERT_MAX_CONCURRENCY`` (default 8); set to 1
    to restore fully serial behaviour.
    """
    try:
        val = int(os.getenv("GRAPH_UPSERT_MAX_CONCURRENCY", "8"))
    except ValueError:
        val = 8
    return max(1, val)


class PartitionedNeptuneAnalyticsAdapter(NeptuneAnalyticsAdapter):
    """Neptune Analytics adapter with logical per-dataset partitioning.

    Registered under the ``neptune_analytics`` provider so cognee's graph
    factory constructs it via the community-adapter path (which passes
    ``database_name``). When partitioning is off, every override falls back to
    the parent and behaviour is identical to the stock Neptune adapter.
    """

    def __init__(
        self,
        graph_database_url: Optional[str] = None,
        graph_database_username: Optional[str] = None,
        graph_database_password: Optional[str] = None,
        graph_database_port: Optional[int] = None,
        graph_database_key: Optional[str] = None,
        database_name: Optional[str] = None,
        graph_id: Optional[str] = None,
        region: Optional[str] = None,
        embedding_engine: Optional[Any] = None,
        **kwargs: Any,
    ) -> None:
        # The community-adapter factory path passes ``graph_database_url`` (the
        # shared neptune-graph://g-... endpoint); derive the graph id from it.
        if graph_id is None and graph_database_url:
            graph_id = graph_database_url.replace(NEPTUNE_ANALYTICS_ENDPOINT_URL, "")
        # Neptune adapter authenticates via the AWS credential chain
        # (AWS_PROFILE / AWS_DEFAULT_REGION); region falls back to the env.
        region = region or os.getenv("AWS_DEFAULT_REGION") or os.getenv("AWS_REGION")

        super().__init__(
            graph_id=graph_id,
            embedding_engine=embedding_engine,
            region=region,
        )

        # Per-dataset partition key. cognee passes the dataset's
        # ``graph_database_name`` as ``database_name`` when this class is in the
        # ``supported_databases`` registry (one cached adapter per dataset).
        # ``None`` -> partitioning off -> every helper below is a no-op and the
        # adapter behaves exactly like the stock shared-graph adapter.
        self._partition: Optional[str] = None
        if _PARTITION_ENABLED:
            name = database_name or kwargs.get("graph_database_name")
            self._partition = str(name) if name else None

        logger.info(
            "PartitionedNeptuneAnalyticsAdapter ready graph_id=%s partition=%s",
            graph_id,
            self._partition,
        )

    # ── Non-blocking query (thread-offloaded) ────────────────────────────
    async def query(self, query: str, params: Optional[Dict[str, Any]] = None) -> List[Any]:
        """Run the blocking Neptune Analytics client call off the event loop.

        The upstream ``NeptuneGraphDB.query`` invokes ``self._client.query`` — a
        synchronous boto3/langchain round-trip — directly inside the coroutine,
        so it blocks the entire event loop for the full AWS round-trip. That
        serializes everything cognee tries to overlap: the
        ``asyncio.gather(add_edges(...), index_graph_edges(...))`` in
        ``add_data_points`` can't run the Milvus embedding work while a graph
        write is in flight, and the per-relationship edge upserts in
        ``add_edges`` can't run concurrently. Offloading the blocking call to a
        worker thread lets those awaits progress in parallel. botocore
        low-level clients are thread-safe for issuing calls, so sharing
        ``self._client`` across threads is safe.
        """
        if params is None:
            params = {}
        try:
            result = await asyncio.to_thread(self._client.query, query, params)
        except Exception as e:  # noqa: BLE001 — mirror parent error semantics
            error_msg = format_neptune_error(e) if format_neptune_error else str(e)
            logger.error("Neptune Analytics query failed: %s", error_msg)
            raise Exception(f"Query execution failed: {error_msg}") from e
        if isinstance(result, list):
            return result
        if isinstance(result, dict):
            return [result]
        return [{"result": result}]

    async def _query_with_conflict_retry(
        self, query: str, params: Dict[str, Any], *, attempts: int = 4
    ) -> None:
        """Run a mutating query, retrying transient Neptune write conflicts.

        Parallel ``MERGE`` queries that touch overlapping nodes can surface
        Neptune Analytics' ``ConcurrentModificationException``. These are
        transient — retry with a short exponential backoff before giving up.
        """
        delay = 0.1
        for attempt in range(1, attempts + 1):
            try:
                await self.query(query, params)
                return
            except Exception as exc:  # noqa: BLE001
                msg = str(exc)
                is_conflict = (
                    "ConcurrentModification" in msg or "conflict" in msg.lower()
                )
                if not is_conflict or attempt == attempts:
                    raise
                await asyncio.sleep(delay)
                delay *= 2

    # ── Partition helpers ────────────────────────────────────────────────
    def _pwhere(self, var: str) -> str:
        """Leading ``WHERE <var>.__partition__ = $partition_val`` (or empty)."""
        if self._partition is not None:
            return f"WHERE {var}.`{PARTITION_PROP}` = ${PARTITION_PARAM}"
        return ""

    def _pand(self, var: str) -> str:
        """`` AND <var>.__partition__ = $partition_val`` to append to a WHERE."""
        if self._partition is not None:
            return f" AND {var}.`{PARTITION_PROP}` = ${PARTITION_PARAM}"
        return ""

    def _pparams(self, extra: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Merge the partition param into a query's params (when partitioned)."""
        params: Dict[str, Any] = dict(extra or {})
        if self._partition is not None:
            params[PARTITION_PARAM] = self._partition
        return params

    def _stamp(self, props: Dict[str, Any]) -> Dict[str, Any]:
        """Return ``props`` with the ``__partition__`` tag added (when partitioned)."""
        if self._partition is not None and isinstance(props, dict):
            return {**props, PARTITION_PROP: self._partition}
        return props

    # ── Writes: stamp __partition__ on every node/edge ───────────────────
    async def add_node(self, node: DataPoint) -> None:
        if self._partition is None:
            return await super().add_node(node)
        props = self._stamp(self._serialize_properties(node.model_dump()))
        query = f"""
        MERGE (n:{self._GRAPH_NODE_LABEL} {{`~id`: $node_id}})
        ON CREATE SET n = $properties, n.updated_at = timestamp()
        ON MATCH SET n += $properties, n.updated_at = timestamp()
        RETURN n
        """
        await self.query(query, {"node_id": str(node.id), "properties": props})

    async def add_nodes(self, nodes: List[DataPoint]) -> None:
        if self._partition is None or not nodes:
            return await super().add_nodes(nodes)
        query = f"""
        UNWIND $nodes AS node
        MERGE (n:{self._GRAPH_NODE_LABEL} {{`~id`: node.node_id}})
        ON CREATE SET n = node.properties, n.updated_at = timestamp()
        ON MATCH SET n += node.properties, n.updated_at = timestamp()
        RETURN count(n) AS nodes_processed
        """
        params = {
            "nodes": [
                {
                    "node_id": str(node.id),
                    "properties": self._stamp(self._serialize_properties(node.model_dump())),
                }
                for node in nodes
            ]
        }
        await self.query(query, params)

    async def add_edge(
        self,
        source_id: str,
        target_id: str,
        relationship_name: str,
        properties: Optional[Dict[str, Any]] = None,
    ) -> None:
        if self._partition is None:
            return await super().add_edge(source_id, target_id, relationship_name, properties)
        props = self._stamp(self._serialize_properties(properties or {}))
        rel_type = _escape_relationship_type(relationship_name)
        query = f"""
        MATCH (source:{self._GRAPH_NODE_LABEL})
        WHERE id(source) = $source_id
        MATCH (target:{self._GRAPH_NODE_LABEL})
        WHERE id(target) = $target_id
        MERGE (source)-[r:{rel_type}]->(target)
        ON CREATE SET r = $properties, r.updated_at = timestamp()
        ON MATCH SET r = $properties, r.updated_at = timestamp()
        RETURN r
        """
        await self.query(
            query,
            {"source_id": source_id, "target_id": target_id, "properties": props},
        )

    async def add_edges(
        self, edges: List[Tuple[str, str, str, Optional[Dict[str, Any]]]]
    ) -> None:
        if self._partition is None or not edges:
            return await super().add_edges(edges)
        edges_by_relationship: Dict[str, list] = {}
        for edge in edges:
            edges_by_relationship.setdefault(edge[2], []).append(edge)

        # Neptune's client call is blocking; the ``query`` override offloads it
        # to a thread, so these per-relationship UNWIND upserts can run
        # concurrently instead of one serial AWS round-trip after another. A
        # bounded semaphore caps in-flight writes to avoid overloading the graph
        # and to keep concurrent-modification conflicts (retried below) rare.
        semaphore = asyncio.Semaphore(_graph_upsert_concurrency())

        async def _upsert_relationship(
            relationship_name: str, edges_for_relationship: list
        ) -> None:
            rel_type = _escape_relationship_type(relationship_name)
            query = f"""
                UNWIND $edges AS edge
                MATCH (source:{self._GRAPH_NODE_LABEL})
                WHERE id(source) = edge.from_node
                MATCH (target:{self._GRAPH_NODE_LABEL})
                WHERE id(target) = edge.to_node
                MERGE (source)-[r:{rel_type}]->(target)
                ON CREATE SET r = edge.properties, r.updated_at = timestamp()
                ON MATCH SET r = edge.properties, r.updated_at = timestamp()
                RETURN count(*) AS edges_processed
                """
            params = {
                "edges": [
                    {
                        "from_node": str(edge[0]),
                        "to_node": str(edge[1]),
                        "relationship_name": relationship_name,
                        "properties": self._stamp(
                            self._serialize_properties(
                                edge[3] if len(edge) > 3 and edge[3] else {}
                            )
                        ),
                    }
                    for edge in edges_for_relationship
                ]
            }
            async with semaphore:
                await self._query_with_conflict_retry(query, params)

        await asyncio.gather(
            *[
                _upsert_relationship(relationship_name, edges_for_relationship)
                for relationship_name, edges_for_relationship in edges_by_relationship.items()
            ]
        )

    # ── Reads: filter by __partition__ ───────────────────────────────────
    async def get_graph_data(self) -> Tuple[List[Any], List[Any]]:
        """All nodes/edges for THIS dataset (drives visualize + EM graph stats)."""
        if self._partition is None:
            return await super().get_graph_data()
        nodes_query = f"""
        MATCH (n:{self._GRAPH_NODE_LABEL})
        {self._pwhere("n")}
        RETURN id(n) AS node_id, properties(n) AS properties
        """
        edges_query = f"""
        MATCH (source:{self._GRAPH_NODE_LABEL})-[r]->(target:{self._GRAPH_NODE_LABEL})
        {self._pwhere("source")}{self._pand("target")}
        RETURN id(source) AS source_id, id(target) AS target_id,
               type(r) AS relationship_name, properties(r) AS properties
        """
        nodes_result = await self.query(nodes_query, self._pparams())
        edges_result = await self.query(edges_query, self._pparams())
        nodes = [(r["node_id"], r["properties"]) for r in nodes_result]
        edges = [
            (r["source_id"], r["target_id"], r["relationship_name"], r["properties"])
            for r in edges_result
        ]
        return (nodes, edges)

    async def _get_model_independent_graph_data(self):
        if self._partition is None:
            return await super()._get_model_independent_graph_data()
        query_string = f"""
            MATCH (n:{self._GRAPH_NODE_LABEL})
            {self._pwhere("n")}
            WITH count(n) AS nodeCount
            MATCH (a:{self._GRAPH_NODE_LABEL})-[r]->(b:{self._GRAPH_NODE_LABEL})
            {self._pwhere("a")}{self._pand("b")}
            RETURN nodeCount AS numVertices, count(r) AS numEdges
        """
        query_response = await self.query(query_string, self._pparams())
        return (
            query_response[0].get("numVertices"),
            query_response[0].get("numEdges"),
        )

    async def _count_self_loops(self):
        if self._partition is None:
            return await super()._count_self_loops()
        query = f"""
        MATCH (n:{self._GRAPH_NODE_LABEL})-[r]->(n:{self._GRAPH_NODE_LABEL})
        {self._pwhere("n")}
        RETURN count(r) AS adapter_loop_count
        """
        result = await self.query(query, self._pparams())
        return result[0]["adapter_loop_count"] if result else 0

    async def _get_connected_components_stat(self):
        # neptune.algo.wcc runs over the whole physical graph; we can only scope
        # the SEED match, so component sizes may include cross-partition reach.
        # node/edge counts (the headline metrics) are exact via the methods
        # above; connected-component stats are best-effort when partitioned.
        if self._partition is None:
            return await super()._get_connected_components_stat()
        query = f"""
        MATCH (n:{self._GRAPH_NODE_LABEL})
        {self._pwhere("n")}
        CALL neptune.algo.wcc(n,{{}})
        YIELD node, component
        RETURN component, count(*) AS size
        ORDER BY size DESC
        """
        try:
            result = await self.query(query, self._pparams())
        except Exception as exc:  # noqa: BLE001 — optional metric, never fatal
            logger.warning("partitioned wcc failed (%s); returning empty components", exc)
            return ([], 0)
        sizes = [record["size"] for record in result] if result else []
        return (sizes, len(result))

    async def get_neighborhood(
        self,
        node_ids: List[str],
        depth: int = 1,
        edge_types: Optional[List[str]] = None,
    ) -> Tuple[List[Any], List[Any]]:
        if self._partition is None or not node_ids:
            return await super().get_neighborhood(node_ids, depth, edge_types)
        rel = f":{'|'.join(edge_types)}" if edge_types else ""
        path_query = f"""
        MATCH (seed:{self._GRAPH_NODE_LABEL})-[{rel}*1..{depth}]-(neighbor:{self._GRAPH_NODE_LABEL})
        WHERE seed.`~id` IN $node_ids{self._pand("seed")}{self._pand("neighbor")}
        RETURN DISTINCT neighbor.`~id` AS nid
        """
        result = await self.query(path_query, self._pparams({"node_ids": node_ids}))
        neighbor_ids = [record["nid"] for record in result if record.get("nid")]
        all_ids = list(set(node_ids) | set(neighbor_ids))

        nodes_query = f"""
        MATCH (n:{self._GRAPH_NODE_LABEL})
        WHERE n.`~id` IN $ids{self._pand("n")}
        RETURN n.`~id` AS node_id, properties(n) AS properties
        """
        nodes_result = await self.query(nodes_query, self._pparams({"ids": all_ids}))
        nodes = [(r["node_id"], r["properties"]) for r in nodes_result]

        edges_query = f"""
        MATCH (source:{self._GRAPH_NODE_LABEL})-[r]->(target:{self._GRAPH_NODE_LABEL})
        WHERE source.`~id` IN $ids AND target.`~id` IN $ids{self._pand("source")}{self._pand("target")}
        RETURN source.`~id` AS source_id, target.`~id` AS target_id,
               type(r) AS relationship_name, properties(r) AS properties
        """
        edges_result = await self.query(edges_query, self._pparams({"ids": all_ids}))
        edges = [
            (r["source_id"], r["target_id"], r["relationship_name"], r["properties"])
            for r in edges_result
        ]
        return (nodes, edges)

    async def get_nodeset_subgraph(
        self, node_type: Type[Any], node_name: List[str]
    ) -> Tuple[List[Any], List[Any]]:
        if self._partition is None:
            return await super().get_nodeset_subgraph(node_type, node_name)
        query = f"""
        UNWIND $names AS wantedName
        MATCH (n:{self._GRAPH_NODE_LABEL})
        WHERE n.name = wantedName AND n.type = $type{self._pand("n")}
        WITH collect(DISTINCT n) AS primary
        UNWIND primary AS p
        OPTIONAL MATCH (p)-[r]-(nbr:{self._GRAPH_NODE_LABEL})
        WHERE nbr.`{PARTITION_PROP}` = ${PARTITION_PARAM}
        WITH primary, collect(DISTINCT nbr) AS nbrs, collect(DISTINCT r) AS rels
        WITH primary + nbrs AS nodelist, rels
        UNWIND nodelist AS node
        WITH collect(DISTINCT node) AS nodes, rels
        MATCH (a:{self._GRAPH_NODE_LABEL})-[r]-(b:{self._GRAPH_NODE_LABEL})
        WHERE a IN nodes AND b IN nodes
        WITH nodes, collect(DISTINCT r) AS all_rels
        RETURN
          [n IN nodes | {{ id: id(n), properties: properties(n) }}] AS rawNodes,
          [r IN all_rels | {{
            source_id: id(startNode(r)),
            target_id: id(endNode(r)),
            type: type(r),
            properties: properties(r)
          }}] AS rawRels
        """
        result = await self.query(
            query, self._pparams({"names": node_name, "type": node_type.__name__})
        )
        if not result:
            return ([], [])
        raw_nodes = result[0]["rawNodes"]
        raw_rels = result[0]["rawRels"]
        nodes = [(n["id"], n["properties"]) for n in raw_nodes]
        edges = [(r["source_id"], r["target_id"], r["type"], r["properties"]) for r in raw_rels]
        return (nodes, edges)

    async def get_filtered_graph_data(self, attribute_filters: list):
        if self._partition is None:
            return await super().get_filtered_graph_data(attribute_filters)
        where_n = []
        where_m = []
        for attribute, values in attribute_filters[0].items():
            values_str = ", ".join(
                f"'{v}'" if isinstance(v, str) else str(v) for v in values
            )
            where_n.append(f"n.{attribute} IN [{values_str}]")
            where_m.append(f"m.{attribute} IN [{values_str}]")
        n_clause = " AND ".join(where_n)
        m_clause = " AND ".join(where_m)

        query_nodes = f"""
           MATCH (n:{self._GRAPH_NODE_LABEL})
           WHERE {n_clause}{self._pand("n")}
           RETURN ID(n) AS id, labels(n) AS labels, properties(n) AS properties
           """
        result_nodes = await self.query(query_nodes, self._pparams())
        nodes = [(record["id"], record["properties"]) for record in result_nodes]

        query_edges = f"""
           MATCH (n:{self._GRAPH_NODE_LABEL})-[r]->(m:{self._GRAPH_NODE_LABEL})
           WHERE {n_clause} AND {m_clause}{self._pand("n")}{self._pand("m")}
           RETURN ID(n) AS source, ID(m) AS target, TYPE(r) AS type, properties(r) AS properties
           """
        result_edges = await self.query(query_edges, self._pparams())
        edges = [
            (record["source"], record["target"], record["type"], record["properties"])
            for record in result_edges
        ]
        return (nodes, edges)

    async def get_document_subgraph(self, data_id: str):
        if self._partition is None:
            return await super().get_document_subgraph(data_id)
        pfilter = self._pand("doc")
        query = f"""
        MATCH (doc)
        WHERE (doc:{self._GRAPH_NODE_LABEL})
        AND doc.type in ['TextDocument', 'PdfDocument']
        AND doc.id = $data_id{pfilter}

        OPTIONAL MATCH (doc)<-[:is_part_of]-(chunk {{type: 'DocumentChunk'}})
        OPTIONAL MATCH (chunk)-[:contains]->(entity {{type: 'Entity'}})
        OPTIONAL MATCH (entity)<-[:contains]-(otherChunk {{type: 'DocumentChunk'}})-[:is_part_of]->(otherDoc)
          WHERE otherDoc.type in ['TextDocument', 'PdfDocument']
          AND otherDoc.id <> doc.id
          AND otherDoc.`{PARTITION_PROP}` = ${PARTITION_PARAM}
        OPTIONAL MATCH (chunk)<-[:made_from]-(made_node {{type: 'TextSummary'}})
        OPTIONAL MATCH (entity)-[:is_a]->(type {{type: 'EntityType'}})
        OPTIONAL MATCH (type)<-[:is_a]-(otherEntity {{type: 'Entity'}})<-[:contains]-(otherChunk {{type: 'DocumentChunk'}})-[:is_part_of]->(otherDoc)
          WHERE otherDoc.type in ['TextDocument', 'PdfDocument']
          AND otherDoc.id <> doc.id
          AND otherDoc.`{PARTITION_PROP}` = ${PARTITION_PARAM}

        WITH doc, entity, chunk, made_node, type, otherDoc
        WHERE otherDoc IS NULL

        RETURN
            collect(DISTINCT doc) as document,
            collect(DISTINCT chunk) as chunks,
            collect(DISTINCT entity) as orphan_entities,
            collect(DISTINCT made_node) as made_from_nodes,
            collect(DISTINCT type) as orphan_types
        """
        result = await self.query(query, self._pparams({"data_id": data_id}))
        return result[0] if result else None

    async def get_degree_one_nodes(self, node_type: str):
        if self._partition is None:
            return await super().get_degree_one_nodes(node_type)
        if not node_type or node_type not in ["Entity", "EntityType"]:
            raise ValueError("node_type must be either 'Entity' or 'EntityType'")
        query = f"""
                MATCH (n:{self._GRAPH_NODE_LABEL})
                WHERE size((n)--()) = 1
                AND n.type = $node_type{self._pand("n")}
                RETURN n
                """
        result = await self.query(query, self._pparams({"node_type": node_type}))
        return [record["n"] for record in result] if result else []

    async def get_disconnected_nodes(self) -> list:
        if self._partition is None:
            return await super().get_disconnected_nodes()
        query = f"""
            MATCH (n:{self._GRAPH_NODE_LABEL})
            WHERE NOT (n)--(){self._pand("n")}
            RETURN COLLECT(ID(n)) as ids
        """
        results = await self.query(query, self._pparams())
        return results[0]["ids"] if len(results) > 0 else []

    # ── Deletes: partition-scoped ────────────────────────────────────────
    async def delete_graph(self) -> None:
        """Delete only THIS dataset's nodes (not the whole shared graph)."""
        if self._partition is None:
            return await super().delete_graph()
        query = f"""
        MATCH (n:{self._GRAPH_NODE_LABEL})
        {self._pwhere("n")}
        DETACH DELETE n
        """
        await self.query(query, self._pparams())
