"""Memgraph graph adapter for cognee 1.1 (vendored).

Why this lives here (and is not ``pip install``ed)
=================================================
cognee ships only Ladybug/Kuzu, Neo4j, Postgres and Neptune in its core
``get_graph_engine`` factory; every other graph store is a *community
adapter*. The published package
``cognee-community-graph-adapter-memgraph`` would be the normal install,
BUT its metadata HARD-PINS ``cognee[neo4j]==0.5.5`` and caps Python at
3.13 - so a plain ``pip install`` would downgrade this deployment's
``cognee==1.1.0`` (detonating every launcher monkey-patch and the
``upstream_ext`` code-graph endpoints) and pip would refuse the wheel on
this Python 3.14 venv anyway.

So we VENDOR the adapter here (it is small and pure-Python) and adapt it
to cognee 1.1's ``GraphDBInterface``. Source:
topoteretes/cognee-community ``packages/graph/memgraph`` (Apache-2.0),
re-implemented against the cognee 1.1 interface.

What changed vs. the 0.5.5-era community adapter
================================================
* ADDED ``get_neighborhood`` - it is an ``@abstractmethod`` in cognee 1.1's
  ``GraphDBInterface``; without it the class cannot be instantiated.
* FIXED return shapes to match cognee 1.1 (and the bundled ``Neo4jAdapter``):
  ``get_graph_data`` / ``get_neighborhood`` / ``get_nodeset_subgraph`` /
  ``get_filtered_graph_data`` return nodes as ``(properties["id"], properties)``
  and edges as ``(source_node_id, target_node_id, type, properties)`` - i.e.
  logical ids from properties, NOT internal ``ID(n)``.
* ADDED node labels on write. cognee tags every node with a base label
  ``__Node__`` plus its DataPoint class name and queries by label
  (``get_nodeset_subgraph``, document subgraphs, degree filters). The
  community adapter wrote unlabelled nodes. We inject labels with plain
  Cypher (``MERGE (n:`__Node__` {id}) SET n:`<Type>``) - NO APOC, because
  Memgraph does not ship ``apoc.create.addLabels`` / ``apoc.merge.relationship``
  / GDS that the cognee ``Neo4jAdapter`` relies on.
* Ported the feedback/frequency-weight and ``get_triplets_batch`` helpers
  (plain Cypher) so retrieval/ranking paths that call them do not hit the
  ``NotImplementedError`` defaults.

Known limitations (single shared graph)
=======================================
* Memgraph Community edition is single-database; under
  ``ENABLE_BACKEND_ACCESS_CONTROL=true`` all datasets share ONE graph (see
  ``memgraph_dataset_database_handler.MemgraphDatasetDatabaseHandler``).
* ``add_nodes`` does NOT union ``belongs_to_set`` across re-cognify (no APOC
  ``coll.toSet``); the latest write wins for that property. Vector isolation
  (Milvus) is unaffected.
* ``get_graph_metrics`` reports basic counts only (no GDS connected-component
  / clustering analytics).
"""

from __future__ import annotations

import asyncio
import json
import os
import re
from collections import defaultdict
from contextlib import asynccontextmanager
from textwrap import dedent
from typing import Any, Dict, List, Optional, Tuple, Type, Union
from uuid import UUID

from cognee.infrastructure.databases.graph.graph_db_interface import GraphDBInterface
from cognee.infrastructure.engine import DataPoint
from cognee.modules.storage.utils import JSONEncoder
from cognee.shared.logging_utils import ERROR, get_logger

from neo4j import AsyncGraphDatabase, AsyncSession
from neo4j.exceptions import Neo4jError

logger = get_logger("MemgraphAdapter", level=ERROR)

# Base label cognee stamps on every node (mirrors Neo4jAdapter.BASE_LABEL).
BASE_LABEL = "__Node__"

# Logical per-dataset graph isolation inside one shared (single-database)
# Memgraph instance. When GRAPH_DATASET_PARTITION is enabled, every node/edge
# is stamped with ``__partition__`` = the dataset's graph_database_name and
# every query filters on it, so datasets never co-mingle even though they share
# one physical graph. Disabled by default -> exact legacy single-graph behaviour.
PARTITION_PROP = "__partition__"
PARTITION_PARAM = "partition_val"
_PARTITION_ENABLED = os.getenv("GRAPH_DATASET_PARTITION", "").strip().lower() in (
    "1",
    "true",
    "yes",
    "on",
)


# ── Memgraph regex compatibility ──────────────────────────────────────
# cognee's NATURAL_LANGUAGE retriever (FEELING_LUCKY can pick it) asks an LLM to
# write Cypher, and the LLM emits Neo4j-flavoured case-insensitive regex like
#   n.name =~ '(?i).*CTO.*'
# Memgraph's regex engine REJECTS the inline ``(?i)`` flag ("Invalid '(?...)'
# zero-width assertion"), so the whole search fails. We rewrite the common form
# to Memgraph-compatible Cypher by lowercasing BOTH sides:
#   toLower(n.name) =~ '.*cto.*'
# and strip any residual inline flags so a query never hard-fails on this.
_CI_REGEX_CMP = re.compile(
    r"(toLower\s*\([^)]*\)|[A-Za-z_][\w.]*)\s*=~\s*(['\"])\(\?i\)(.*?)\2",
    re.IGNORECASE | re.DOTALL,
)


def _memgraphify(query: str) -> str:
    """Rewrite Neo4j-style ``=~ '(?i)…'`` regex into Memgraph-compatible Cypher."""
    if not query or "(?i)" not in query:
        return query

    def _sub(m: "re.Match[str]") -> str:
        operand, quote, pattern = m.group(1).strip(), m.group(2), m.group(3).lower()
        left = operand if operand.lower().startswith("tolower") else f"toLower({operand})"
        return f"{left} =~ {quote}{pattern}{quote}"

    out = _CI_REGEX_CMP.sub(_sub, query)
    # Defensive: drop any inline flags the rewrite above didn't cover so Memgraph
    # never errors on them (case-insensitivity is already handled by toLower).
    return out.replace("(?i)", "").replace("(?I)", "")


def _escape_label(label: str) -> str:
    """Backtick-safe label name for inline Cypher injection.

    Labels come from Python DataPoint class names (and the constant base
    label), never user input, but we still strip backticks defensively.
    """
    return str(label).replace("`", "")


class MemgraphAdapter(GraphDBInterface):
    """``GraphDBInterface`` implementation backed by Memgraph over Bolt.

    Memgraph speaks the Bolt protocol, so we reuse the official ``neo4j``
    async driver. The constructor signature matches what cognee's
    ``get_graph_engine`` factory passes to a registered community adapter
    (``graph_database_url/username/password/port/key/database_name``); extras
    are absorbed by ``**kwargs``.
    """

    name = "Memgraph"

    def __init__(
        self,
        graph_database_url: str,
        graph_database_username: Optional[str] = None,
        graph_database_password: Optional[str] = None,
        driver: Optional[Any] = None,
        **kwargs: Any,
    ):
        auth = None
        if graph_database_username and graph_database_password:
            auth = (graph_database_username, graph_database_password)

        self.driver = driver or AsyncGraphDatabase.driver(
            graph_database_url,
            auth=auth,
            max_connection_lifetime=120,
            keep_alive=True,
        )

        # Per-dataset partition key. cognee's graph-engine factory passes the
        # dataset's ``graph_database_name`` as ``database_name`` (one cached
        # adapter instance per dataset). We use that string as a logical
        # partition tag. ``None`` -> partitioning off -> all helpers below are
        # no-ops and the adapter behaves exactly as the legacy shared graph.
        self._partition: Optional[str] = None
        if _PARTITION_ENABLED:
            name = kwargs.get("database_name") or kwargs.get("graph_database_name")
            self._partition = str(name) if name else None

    # ------------------------------------------------------------------ #
    # Partition helpers (no-ops unless GRAPH_DATASET_PARTITION is enabled)
    # ------------------------------------------------------------------ #
    def _pparams(self, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Merge the partition bind value into a query params dict."""
        merged = dict(params or {})
        if self._partition is not None:
            merged[PARTITION_PARAM] = self._partition
        return merged

    @property
    def _pmap(self) -> str:
        """Fragment appended INSIDE an existing ``{...}`` node map (leading comma)."""
        if self._partition is not None:
            return f", `{PARTITION_PROP}`: ${PARTITION_PARAM}"
        return ""

    @property
    def _ponly(self) -> str:
        """Standalone ``{__partition__: $partition_val}`` map (or empty)."""
        if self._partition is not None:
            return f"{{`{PARTITION_PROP}`: ${PARTITION_PARAM}}}"
        return ""

    def _pand(self, var: str) -> str:
        """`` AND <var>.__partition__ = $partition_val`` to append to a WHERE."""
        if self._partition is not None:
            return f" AND {var}.`{PARTITION_PROP}` = ${PARTITION_PARAM}"
        return ""

    def _pwhere(self, var: str) -> str:
        """Leading ``WHERE <var>.__partition__ = $partition_val`` (or empty)."""
        if self._partition is not None:
            return f"WHERE {var}.`{PARTITION_PROP}` = ${PARTITION_PARAM}"
        return ""

    # ------------------------------------------------------------------ #
    # Session / query primitives
    # ------------------------------------------------------------------ #
    @asynccontextmanager
    async def get_session(self) -> AsyncSession:
        async with self.driver.session() as session:
            yield session

    async def query(
        self,
        query: str,
        params: Optional[Dict[str, Any]] = None,
    ) -> List[Dict[str, Any]]:
        safe = _memgraphify(query)
        if safe != query:
            logger.info(
                "[MEMGRAPH] rewrote Neo4j-style case-insensitive regex for "
                "Memgraph compatibility"
            )
        try:
            async with self.get_session() as session:
                result = await session.run(safe, parameters=params)
                return await result.data()
        except Neo4jError as error:
            logger.error("Memgraph query error: %s", error, exc_info=True)
            raise error

    async def initialize(self) -> None:
        """Best-effort index on the base label to speed up id lookups/MERGE.

        Not required for correctness; ignored if the syntax/version differs.
        """
        try:
            await self.query(f"CREATE INDEX ON :`{BASE_LABEL}`(id);")
            if self._partition is not None:
                # Speeds up per-partition filtering once many datasets coexist.
                await self.query(f"CREATE INDEX ON :`{BASE_LABEL}`(`{PARTITION_PROP}`);")
        except Exception as exc:  # pragma: no cover - index is optional
            logger.warning("Memgraph index creation skipped: %s", exc)

    async def is_empty(self) -> bool:
        result = await self.query(
            f"MATCH (n) {self._pwhere('n')} RETURN true AS exists LIMIT 1;",
            self._pparams(),
        )
        return len(result) == 0

    # ------------------------------------------------------------------ #
    # Serialization helpers
    # ------------------------------------------------------------------ #
    def serialize_properties(self, properties: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Coerce property values into Memgraph-storable scalars/lists.

        UUIDs -> str, dicts -> JSON string. Lists of scalars are left as-is
        (Memgraph supports list properties); lists containing dicts are
        JSON-encoded to avoid nested-map property errors.
        """
        if properties is None:
            properties = {}
        serialized: Dict[str, Any] = {}
        for key, value in properties.items():
            if isinstance(value, UUID):
                serialized[key] = str(value)
            elif isinstance(value, dict):
                serialized[key] = json.dumps(value, cls=JSONEncoder)
            elif isinstance(value, list) and any(isinstance(item, dict) for item in value):
                serialized[key] = json.dumps(value, cls=JSONEncoder)
            else:
                serialized[key] = value
        return serialized

    def _flatten_edge_properties(self, properties: Dict[str, Any]) -> Dict[str, Any]:
        """Flatten nested edge properties (Memgraph rejects map properties).

        Mirrors Neo4jAdapter: ``weights`` dict -> ``weight_<name>`` scalars;
        any other dict/list -> ``<key>_json`` string.
        """
        flattened: Dict[str, Any] = {}
        for key, value in properties.items():
            if key == "weights" and isinstance(value, dict):
                for weight_name, weight_value in value.items():
                    flattened[f"weight_{weight_name}"] = weight_value
            elif isinstance(value, dict):
                flattened[f"{key}_json"] = json.dumps(value, cls=JSONEncoder)
            elif isinstance(value, list):
                flattened[f"{key}_json"] = json.dumps(value, cls=JSONEncoder)
            else:
                flattened[key] = value
        return flattened

    # ------------------------------------------------------------------ #
    # Node writes
    # ------------------------------------------------------------------ #
    async def has_node(self, node_id: str) -> bool:
        results = await self.query(
            f"""
            MATCH (n:`{BASE_LABEL}`)
            WHERE n.id = $node_id{self._pand("n")}
            RETURN COUNT(n) > 0 AS node_exists
            """,
            self._pparams({"node_id": node_id}),
        )
        return results[0]["node_exists"] if results else False

    async def add_node(self, node: DataPoint, properties: Optional[Dict[str, Any]] = None) -> None:
        label = _escape_label(type(node).__name__)
        serialized = self.serialize_properties(node.model_dump())
        # Partition is part of the MERGE key so the same id in another dataset
        # creates a DISTINCT node instead of merging into this one.
        query = dedent(
            f"""
            MERGE (n:`{BASE_LABEL}` {{id: $node_id{self._pmap}}})
            SET n:`{label}`
            SET n += $properties, n.updated_at = timestamp()
            RETURN n.id AS nodeId
            """
        )
        return await self.query(
            query,
            self._pparams({"node_id": str(node.id), "properties": serialized}),
        )

    async def add_nodes(self, nodes: List[DataPoint]) -> None:
        # Group by DataPoint class so each label can be injected statically
        # (Memgraph has no dynamic SET-label without APOC).
        grouped: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
        for node in nodes:
            label = _escape_label(type(node).__name__)
            grouped[label].append(
                {
                    "node_id": str(node.id),
                    "properties": self.serialize_properties(dict(node)),
                }
            )

        for label, items in grouped.items():
            # Partition in the MERGE key (constant per call) keeps datasets
            # from fusing same-id entities.
            query = dedent(
                f"""
                UNWIND $nodes AS node
                MERGE (n:`{BASE_LABEL}` {{id: node.node_id{self._pmap}}})
                SET n:`{label}`
                SET n += node.properties, n.updated_at = timestamp()
                """
            )
            await self.query(query, self._pparams({"nodes": items}))

    async def get_node(self, node_id: str) -> Optional[Dict[str, Any]]:
        results = await self.query(
            f"MATCH (node:`{BASE_LABEL}` {{id: $node_id{self._pmap}}}) RETURN node",
            self._pparams({"node_id": node_id}),
        )
        return results[0]["node"] if results else None

    async def get_nodes(self, node_ids: List[str]) -> List[Dict[str, Any]]:
        results = await self.query(
            f"""
            UNWIND $node_ids AS id
            MATCH (node:`{BASE_LABEL}` {{id: id{self._pmap}}})
            RETURN node
            """,
            self._pparams({"node_ids": node_ids}),
        )
        return [result["node"] for result in results]

    async def delete_node(self, node_id: str) -> None:
        return await self.query(
            f"MATCH (node:`{BASE_LABEL}` {{id: $node_id{self._pmap}}}) DETACH DELETE node",
            self._pparams({"node_id": node_id}),
        )

    async def delete_nodes(self, node_ids: List[str]) -> None:
        return await self.query(
            f"""
            UNWIND $node_ids AS id
            MATCH (node:`{BASE_LABEL}` {{id: id{self._pmap}}})
            DETACH DELETE node
            """,
            self._pparams({"node_ids": node_ids}),
        )

    # ------------------------------------------------------------------ #
    # Edge writes
    # ------------------------------------------------------------------ #
    async def has_edge(self, from_node: UUID, to_node: UUID, edge_label: str) -> bool:
        results = await self.query(
            f"""
            MATCH (from_node:`{BASE_LABEL}`)-[r:`{_escape_label(edge_label)}`]->(to_node:`{BASE_LABEL}`)
            WHERE from_node.id = $from_node_id AND to_node.id = $to_node_id{self._pand("from_node")}{self._pand("to_node")}
            RETURN COUNT(r) > 0 AS edge_exists
            """,
            self._pparams({"from_node_id": str(from_node), "to_node_id": str(to_node)}),
        )
        return results[0]["edge_exists"] if results else False

    async def has_edges(self, edges) -> List[Any]:
        query = f"""
        UNWIND $edges AS edge
        MATCH (a)-[r]->(b)
        WHERE a.id = edge.from_node AND b.id = edge.to_node
          AND type(r) = edge.relationship_name{self._pand("a")}{self._pand("b")}
        RETURN edge.from_node AS from_node, edge.to_node AS to_node,
               edge.relationship_name AS relationship_name, count(r) > 0 AS edge_exists
        """
        params = {
            "edges": [
                {
                    "from_node": str(edge[0]),
                    "to_node": str(edge[1]),
                    "relationship_name": edge[2],
                }
                for edge in edges
            ],
        }
        results = await self.query(query, self._pparams(params))
        # cognee's retrieve_existing_edges expects the existing edges as
        # (source_id, target_id, relationship_name) tuples (it indexes edge[0..2]),
        # not booleans. The MATCH only returns rows for edges that exist.
        return [
            (
                result["from_node"],
                result["to_node"],
                result["relationship_name"],
            )
            for result in results
            if result.get("edge_exists")
        ]

    async def add_edge(
        self,
        from_node: UUID,
        to_node: UUID,
        relationship_name: str,
        edge_properties: Optional[Dict[str, Any]] = None,
    ) -> None:
        serialized = self._flatten_edge_properties(
            self.serialize_properties(
                {
                    **(edge_properties or {}),
                    "source_node_id": str(from_node),
                    "target_node_id": str(to_node),
                }
            )
        )
        # Stamp the edge with the partition (endpoints are already scoped, so
        # no cross-partition edge can be created) for edge-by-id lookups.
        if self._partition is not None:
            serialized[PARTITION_PROP] = self._partition
        query = dedent(
            f"""
            MATCH (from_node:`{BASE_LABEL}` {{id: $from_node{self._pmap}}}),
                  (to_node:`{BASE_LABEL}` {{id: $to_node{self._pmap}}})
            MERGE (from_node)-[r:`{_escape_label(relationship_name)}`]->(to_node)
            ON CREATE SET r += $properties, r.updated_at = timestamp()
            ON MATCH SET r += $properties, r.updated_at = timestamp()
            RETURN r
            """
        )
        return await self.query(
            query,
            self._pparams(
                {
                    "from_node": str(from_node),
                    "to_node": str(to_node),
                    "properties": serialized,
                }
            ),
        )

    async def add_edges(self, edges: List[Tuple[str, str, str, Dict[str, Any]]]) -> None:
        # Group by relationship type so it can be injected statically (no
        # apoc.merge.relationship on Memgraph).
        grouped: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
        for src, dst, rel_type, properties in edges:
            edge_props = self._flatten_edge_properties(
                {
                    **(properties if properties else {}),
                    "source_node_id": str(src),
                    "target_node_id": str(dst),
                }
            )
            if self._partition is not None:
                edge_props[PARTITION_PROP] = self._partition
            grouped[_escape_label(rel_type)].append(
                {
                    "from_node": str(src),
                    "to_node": str(dst),
                    "properties": edge_props,
                }
            )

        for rel_type, rel_edges in grouped.items():
            query = dedent(
                f"""
                UNWIND $edges AS edge
                MATCH (from_node:`{BASE_LABEL}` {{id: edge.from_node{self._pmap}}}),
                      (to_node:`{BASE_LABEL}` {{id: edge.to_node{self._pmap}}})
                MERGE (from_node)-[r:`{rel_type}`]->(to_node)
                ON CREATE SET r += edge.properties, r.updated_at = timestamp()
                ON MATCH SET r += edge.properties, r.updated_at = timestamp()
                """
            )
            await self.query(query, self._pparams({"edges": rel_edges}))

    async def get_edges(self, node_id: str) -> List[Tuple[str, str, Dict[str, Any]]]:
        results = await self.query(
            f"""
            MATCH (n:`{BASE_LABEL}` {{id: $node_id{self._pmap}}})-[r]-(m)
            RETURN n, r, m
            """,
            self._pparams({"node_id": node_id}),
        )
        return [
            (
                result["n"]["id"],
                result["m"]["id"],
                {"relationship_name": result["r"][1]},
            )
            for result in results
        ]

    # ------------------------------------------------------------------ #
    # Traversal / neighbourhood
    # ------------------------------------------------------------------ #
    async def get_predecessors(self, node_id: str, edge_label: Optional[str] = None) -> List[Any]:
        if edge_label is not None:
            query = f"""
            MATCH (node:`{BASE_LABEL}`)<-[r:`{_escape_label(edge_label)}`]-(predecessor)
            WHERE node.id = $node_id{self._pand("node")}{self._pand("predecessor")}
            RETURN predecessor
            """
        else:
            query = f"""
            MATCH (node:`{BASE_LABEL}`)<-[r]-(predecessor)
            WHERE node.id = $node_id{self._pand("node")}{self._pand("predecessor")}
            RETURN predecessor
            """
        results = await self.query(query, self._pparams({"node_id": node_id}))
        return [result["predecessor"] for result in results]

    async def get_successors(self, node_id: str, edge_label: Optional[str] = None) -> List[Any]:
        if edge_label is not None:
            query = f"""
            MATCH (node:`{BASE_LABEL}`)-[r:`{_escape_label(edge_label)}`]->(successor)
            WHERE node.id = $node_id{self._pand("node")}{self._pand("successor")}
            RETURN successor
            """
        else:
            query = f"""
            MATCH (node:`{BASE_LABEL}`)-[r]->(successor)
            WHERE node.id = $node_id{self._pand("node")}{self._pand("successor")}
            RETURN successor
            """
        results = await self.query(query, self._pparams({"node_id": node_id}))
        return [result["successor"] for result in results]

    async def get_neighbors(self, node_id: str) -> List[Dict[str, Any]]:
        query = f"""
        MATCH (n:`{BASE_LABEL}` {{id: $node_id{self._pmap}}})--(m:`{BASE_LABEL}`)
        RETURN DISTINCT properties(m) AS properties
        """
        result = await self.query(query, self._pparams({"node_id": node_id}))
        return [row["properties"] for row in result] if result else []

    async def get_connections(
        self, node_id: Union[str, UUID]
    ) -> List[Tuple[Dict[str, Any], Dict[str, Any], Dict[str, Any]]]:
        predecessors_query = f"""
        MATCH (node:`{BASE_LABEL}`)<-[relation]-(neighbour)
        WHERE node.id = $node_id{self._pand("node")}{self._pand("neighbour")}
        RETURN neighbour, relation, node
        """
        successors_query = f"""
        MATCH (node:`{BASE_LABEL}`)-[relation]->(neighbour)
        WHERE node.id = $node_id{self._pand("node")}{self._pand("neighbour")}
        RETURN node, relation, neighbour
        """
        predecessors, successors = await asyncio.gather(
            self.query(predecessors_query, self._pparams({"node_id": str(node_id)})),
            self.query(successors_query, self._pparams({"node_id": str(node_id)})),
        )

        connections = []
        for record in predecessors:
            relation = record["relation"]
            connections.append((relation[0], {"relationship_name": relation[1]}, relation[2]))
        for record in successors:
            relation = record["relation"]
            connections.append((relation[0], {"relationship_name": relation[1]}, relation[2]))
        return connections

    async def get_neighborhood(
        self,
        node_ids: List[str],
        depth: int = 1,
        edge_types: Optional[List[str]] = None,
    ) -> Tuple[List[Tuple[str, Dict[str, Any]]], List[Tuple[str, str, str, Dict[str, Any]]]]:
        if not node_ids:
            logger.warning("No node IDs provided for neighborhood retrieval.")
            return [], []

        if edge_types:
            path_query = f"""
            MATCH path = (seed)-[*1..{int(depth)}]-(neighbor)
            WHERE seed.id IN $node_ids{self._pand("seed")}
              AND ALL(r IN relationships(path) WHERE TYPE(r) IN $edge_types)
            RETURN DISTINCT neighbor.id AS nid
            """
        else:
            path_query = f"""
            MATCH (seed)-[*1..{int(depth)}]-(neighbor)
            WHERE seed.id IN $node_ids{self._pand("seed")}
            RETURN DISTINCT neighbor.id AS nid
            """

        params: Dict[str, Any] = {"node_ids": node_ids}
        if edge_types:
            params["edge_types"] = edge_types

        result = await self.query(path_query, self._pparams(params))
        neighbor_ids = [record["nid"] for record in result if record.get("nid")]
        all_ids = list(set(node_ids) | set(neighbor_ids))

        # ids are no longer globally unique once partitioned, so scope the
        # id-IN lookups to this partition too.
        nodes_result = await self.query(
            f"""
            MATCH (n)
            WHERE n.id IN $ids{self._pand("n")}
            RETURN n.id AS id, properties(n) AS properties
            """,
            self._pparams({"ids": all_ids}),
        )
        nodes = [(record["properties"]["id"], record["properties"]) for record in nodes_result]

        edges_result = await self.query(
            f"""
            MATCH (n)-[r]->(m)
            WHERE n.id IN $ids AND m.id IN $ids{self._pand("n")}{self._pand("m")}
            RETURN properties(r) AS properties, TYPE(r) AS type
            """,
            self._pparams({"ids": all_ids}),
        )
        edges = self._records_to_edges(edges_result)
        return (nodes, edges)

    # ------------------------------------------------------------------ #
    # Bulk reads
    # ------------------------------------------------------------------ #
    @staticmethod
    def _records_to_edges(records: List[Dict[str, Any]]) -> List[Tuple[str, str, str, Dict[str, Any]]]:
        edges = []
        for record in records:
            props = record["properties"] or {}
            source = props.get("source_node_id")
            target = props.get("target_node_id")
            if source is None or target is None:
                continue
            edges.append((source, target, record["type"], props))
        return edges

    async def get_graph_data(
        self,
    ) -> Tuple[List[Tuple[str, Dict[str, Any]]], List[Tuple[str, str, str, Dict[str, Any]]]]:
        node_records = await self.query(
            f"MATCH (n) {self._pwhere('n')} RETURN properties(n) AS properties",
            self._pparams(),
        )
        nodes = [
            (record["properties"]["id"], record["properties"])
            for record in node_records
            if record["properties"] and record["properties"].get("id") is not None
        ]

        edge_records = await self.query(
            f"""
            MATCH (n)-[r]->(m)
            {self._pwhere("n")}{self._pand("m")}
            RETURN TYPE(r) AS type, properties(r) AS properties
            """,
            self._pparams(),
        )
        edges = self._records_to_edges(edge_records)
        logger.info("Retrieved %d nodes and %d edges", len(nodes), len(edges))
        return (nodes, edges)

    async def get_filtered_graph_data(
        self, attribute_filters: List[Dict[str, List[Union[str, int]]]]
    ) -> Tuple[List[Tuple[str, Dict[str, Any]]], List[Tuple[str, str, str, Dict[str, Any]]]]:
        where_clauses = []
        for attribute, values in attribute_filters[0].items():
            values_str = ", ".join(
                f"'{value}'" if isinstance(value, str) else str(value) for value in values
            )
            where_clauses.append(f"n.{attribute} IN [{values_str}]")
        where_clause = " AND ".join(where_clauses)

        node_records = await self.query(
            f"""
            MATCH (n)
            WHERE {where_clause}{self._pand("n")}
            RETURN properties(n) AS properties
            """,
            self._pparams(),
        )
        nodes = [
            (record["properties"]["id"], record["properties"])
            for record in node_records
            if record["properties"] and record["properties"].get("id") is not None
        ]

        edge_records = await self.query(
            f"""
            MATCH (n)-[r]->(m)
            WHERE {where_clause} AND {where_clause.replace("n.", "m.")}{self._pand("n")}{self._pand("m")}
            RETURN TYPE(r) AS type, properties(r) AS properties
            """,
            self._pparams(),
        )
        edges = self._records_to_edges(edge_records)
        return (nodes, edges)

    async def get_nodeset_subgraph(
        self,
        node_type: Type[Any],
        node_name: List[str],
        node_name_filter_operator: str = "OR",
    ) -> Tuple[List[Tuple[str, dict]], List[Tuple[str, str, str, dict]]]:
        label = _escape_label(node_type.__name__)

        if node_name_filter_operator == "OR":
            query = f"""
            UNWIND $names AS wantedName
            MATCH (n:`{label}`)
            WHERE n.name = wantedName{self._pand("n")}
            WITH collect(DISTINCT n) AS primary
            UNWIND primary AS p
            OPTIONAL MATCH (p)--(nbr)
            WITH primary, collect(DISTINCT nbr) AS nbrs
            WITH primary + nbrs AS nodelist
            UNWIND nodelist AS node
            WITH collect(DISTINCT node) AS nodes
            MATCH (a)-[r]-(b)
            WHERE a IN nodes AND b IN nodes
            WITH nodes, collect(DISTINCT r) AS rels
            RETURN
              [n IN nodes | {{ id: n.id, properties: properties(n) }}] AS rawNodes,
              [r IN rels  | {{ type: type(r), properties: properties(r) }}] AS rawRels
            """
        else:
            query = f"""
            UNWIND $names AS wantedName
            MATCH (n:`{label}`)
            WHERE n.name = wantedName{self._pand("n")}
            WITH collect(DISTINCT n) AS primary
            UNWIND primary AS p
            MATCH (p)--(nbr)
            WITH primary, nbr, COUNT(DISTINCT p) AS matched_count
            WHERE matched_count = size(primary)
            WITH primary, collect(DISTINCT nbr) AS nbrs
            WITH primary + nbrs AS nodelist
            UNWIND nodelist AS node
            WITH collect(DISTINCT node) AS nodes
            MATCH (a)-[r]-(b)
            WHERE a IN nodes AND b IN nodes
            WITH nodes, collect(DISTINCT r) AS rels
            RETURN
              [n IN nodes | {{ id: n.id, properties: properties(n) }}] AS rawNodes,
              [r IN rels  | {{ type: type(r), properties: properties(r) }}] AS rawRels
            """

        result = await self.query(query, self._pparams({"names": node_name}))
        if not result:
            return [], []

        raw_nodes = result[0]["rawNodes"]
        raw_rels = result[0]["rawRels"]

        nodes = [(n["properties"]["id"], n["properties"]) for n in raw_nodes]
        edges = []
        for r in raw_rels:
            props = r["properties"] or {}
            source = props.get("source_node_id")
            target = props.get("target_node_id")
            if source is None or target is None:
                continue
            edges.append((source, target, r["type"], props))
        return nodes, edges

    async def delete_graph(self) -> None:
        # Scoped to this partition when enabled; full wipe otherwise (legacy).
        return await self.query(
            f"MATCH (node {self._ponly}) DETACH DELETE node;",
            self._pparams(),
        )

    # ------------------------------------------------------------------ #
    # Feedback / frequency weights (ported, plain Cypher)
    # ------------------------------------------------------------------ #
    async def get_node_feedback_weights(self, node_ids: List[str]) -> Dict[str, float]:
        valid = [nid for nid in node_ids if isinstance(nid, str) and nid]
        if not valid:
            return {}
        results = await self.query(
            f"""
            UNWIND $node_ids AS node_id
            MATCH (n:`{BASE_LABEL}` {{id: node_id{self._pmap}}})
            RETURN n.id AS node_id, coalesce(n.feedback_weight, $default_weight) AS feedback_weight
            """,
            self._pparams({"node_ids": valid, "default_weight": 0.5}),
        )
        return {
            str(row["node_id"]): float(row["feedback_weight"])
            for row in results
            if row.get("node_id") is not None
        }

    async def set_node_feedback_weights(
        self, node_feedback_weights: Dict[str, float]
    ) -> Dict[str, bool]:
        if not node_feedback_weights:
            return {}
        node_ids = list(node_feedback_weights.keys())
        items = [
            {"node_id": nid, "feedback_weight": float(weight)}
            for nid, weight in node_feedback_weights.items()
            if isinstance(nid, str) and nid
        ]
        if not items:
            return {nid: False for nid in node_ids}
        results = await self.query(
            f"""
            UNWIND $items AS item
            MATCH (n:`{BASE_LABEL}` {{id: item.node_id{self._pmap}}})
            SET n.feedback_weight = item.feedback_weight, n.updated_at = timestamp()
            RETURN n.id AS node_id
            """,
            self._pparams({"items": items}),
        )
        updated = {str(r["node_id"]) for r in results if r.get("node_id") is not None}
        return {nid: (nid in updated) for nid in node_ids}

    async def get_edge_feedback_weights(self, edge_object_ids: List[str]) -> Dict[str, float]:
        valid = [eid for eid in edge_object_ids if isinstance(eid, str) and eid]
        if not valid:
            return {}
        results = await self.query(
            f"""
            UNWIND $edge_object_ids AS edge_object_id
            MATCH ()-[r]->()
            WHERE r.edge_object_id = edge_object_id{self._pand("r")}
            RETURN r.edge_object_id AS edge_object_id,
                   coalesce(r.feedback_weight, $default_weight) AS feedback_weight
            """,
            self._pparams({"edge_object_ids": valid, "default_weight": 0.5}),
        )
        return {
            str(row["edge_object_id"]): float(row["feedback_weight"])
            for row in results
            if row.get("edge_object_id") is not None
        }

    async def set_edge_feedback_weights(
        self, edge_feedback_weights: Dict[str, float]
    ) -> Dict[str, bool]:
        if not edge_feedback_weights:
            return {}
        edge_ids = list(edge_feedback_weights.keys())
        items = [
            {"edge_object_id": eid, "feedback_weight": float(weight)}
            for eid, weight in edge_feedback_weights.items()
            if isinstance(eid, str) and eid
        ]
        if not items:
            return {eid: False for eid in edge_ids}
        results = await self.query(
            f"""
            UNWIND $items AS item
            MATCH ()-[r]->()
            WHERE r.edge_object_id = item.edge_object_id{self._pand("r")}
            SET r.feedback_weight = item.feedback_weight, r.updated_at = timestamp()
            RETURN r.edge_object_id AS edge_object_id
            """,
            self._pparams({"items": items}),
        )
        updated = {str(r["edge_object_id"]) for r in results if r.get("edge_object_id") is not None}
        return {eid: (eid in updated) for eid in edge_ids}

    async def get_triplets_batch(self, offset: int, limit: int) -> List[Dict[str, Any]]:
        return await self.query(
            f"""
            MATCH (start_node:`{BASE_LABEL}` {self._ponly})-[relationship]->(end_node:`{BASE_LABEL}` {self._ponly})
            RETURN start_node, properties(relationship) AS relationship_properties, end_node
            SKIP $offset LIMIT $limit
            """,
            self._pparams({"offset": offset, "limit": limit}),
        )

    # ------------------------------------------------------------------ #
    # Metrics (basic counts only - no GDS on Memgraph)
    # ------------------------------------------------------------------ #
    async def get_graph_metrics(self, include_optional: bool = False) -> Dict[str, Any]:
        try:
            node_count = await self.query(
                f"MATCH (n) {self._pwhere('n')} RETURN count(n) AS c",
                self._pparams(),
            )
            edge_count = await self.query(
                f"MATCH ()-[r]->() {self._pwhere('r')} RETURN count(r) AS c",
                self._pparams(),
            )
            num_nodes = node_count[0]["c"] if node_count else 0
            num_edges = edge_count[0]["c"] if edge_count else 0

            metrics = {
                "num_nodes": num_nodes,
                "num_edges": num_edges,
                "mean_degree": (2 * num_edges) / num_nodes if num_nodes else 0,
                "edge_density": num_edges / (num_nodes * (num_nodes - 1)) if num_nodes > 1 else 0,
                # Connected-component / clustering analytics need GDS, which
                # Memgraph CE does not ship - reported as unknown.
                "num_connected_components": -1,
                "sizes_of_connected_components": [],
                "num_selfloops": -1,
                "diameter": -1,
                "avg_shortest_path_length": -1,
                "avg_clustering": -1,
            }
            return metrics
        except Exception as exc:
            logger.error("Failed to get Memgraph graph metrics: %s", exc)
            return {
                "num_nodes": 0,
                "num_edges": 0,
                "mean_degree": 0,
                "edge_density": 0,
                "num_connected_components": -1,
                "sizes_of_connected_components": [],
                "num_selfloops": -1,
                "diameter": -1,
                "avg_shortest_path_length": -1,
                "avg_clustering": -1,
            }
