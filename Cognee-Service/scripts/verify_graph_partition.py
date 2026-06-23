"""Verify Memgraph logical per-dataset partitioning (GRAPH_DATASET_PARTITION).

Read-only. Connects straight to Memgraph over Bolt (same connection the vendored
``MemgraphAdapter`` uses) and reports whether the built graph is partition-based:

  1. Total nodes / edges.
  2. Nodes grouped by ``__partition__`` (one ``ds_<dataset_id>`` bucket per
     dataset is the expected, healthy shape).
  3. Edges grouped by ``__partition__``.
  4. Legacy / unpartitioned objects (``__partition__`` IS NULL) - should be 0
     after a clean reset + re-ingest with the flag on.
  5. Cross-partition edges (endpoints in different partitions) - MUST be 0;
     any non-zero count means isolation is broken.

Verdict at the end: PARTITIONED / NOT PARTITIONED / MIXED.

Usage (in the cognee venv, so neo4j driver + .env are available):
    python Cognee-Service/scripts/verify_graph_partition.py

Env (defaults match the upstream cognee .env):
    GRAPH_DATABASE_URL       bolt://localhost:7687
    GRAPH_DATABASE_USERNAME  (blank)
    GRAPH_DATABASE_PASSWORD  (blank)
"""

from __future__ import annotations

import os
import sys

try:
    from neo4j import GraphDatabase
except ImportError:
    print("ERROR: neo4j driver not importable - run this inside the cognee venv.")
    sys.exit(1)

# Best-effort .env load so running outside the launcher still picks up creds.
try:
    from dotenv import load_dotenv

    load_dotenv(override=False)
except Exception:
    pass


URL = os.environ.get("GRAPH_DATABASE_URL", "bolt://localhost:7687")
USER = os.environ.get("GRAPH_DATABASE_USERNAME", "") or ""
PWD = os.environ.get("GRAPH_DATABASE_PASSWORD", "") or ""
FLAG = os.environ.get("GRAPH_DATASET_PARTITION", "").strip().lower() in (
    "1",
    "true",
    "yes",
    "on",
)


def q(session, cypher: str):
    return list(session.run(cypher))


def main() -> None:
    print(f"connecting to {URL}  (GRAPH_DATASET_PARTITION={'on' if FLAG else 'off'})")
    auth = (USER, PWD) if USER and PWD else None
    driver = GraphDatabase.driver(URL, auth=auth)
    try:
        with driver.session() as s:
            total_nodes = q(s, "MATCH (n) RETURN count(n) AS c")[0]["c"]
            total_edges = q(s, "MATCH ()-[r]->() RETURN count(r) AS c")[0]["c"]
            print(f"\ntotal nodes={total_nodes}  edges={total_edges}")

            print("\n-- nodes by __partition__ --")
            node_rows = q(
                s,
                "MATCH (n) RETURN n.`__partition__` AS p, count(n) AS c "
                "ORDER BY c DESC",
            )
            tagged_nodes = 0
            for r in node_rows:
                p = r["p"]
                label = repr(p) if p is not None else "<NULL / unpartitioned>"
                print(f"  {label}: {r['c']}")
                if p is not None:
                    tagged_nodes += r["c"]

            print("\n-- edges by __partition__ --")
            edge_rows = q(
                s,
                "MATCH ()-[r]->() RETURN r.`__partition__` AS p, count(r) AS c "
                "ORDER BY c DESC",
            )
            for r in edge_rows:
                p = r["p"]
                label = repr(p) if p is not None else "<NULL / unpartitioned>"
                print(f"  {label}: {r['c']}")

            null_nodes = q(
                s, "MATCH (n) WHERE n.`__partition__` IS NULL RETURN count(n) AS c"
            )[0]["c"]
            null_edges = q(
                s,
                "MATCH ()-[r]->() WHERE r.`__partition__` IS NULL RETURN count(r) AS c",
            )[0]["c"]

            cross = q(
                s,
                "MATCH (a)-[r]->(b) "
                "WHERE a.`__partition__` IS NOT NULL "
                "AND b.`__partition__` IS NOT NULL "
                "AND a.`__partition__` <> b.`__partition__` "
                "RETURN count(r) AS c",
            )[0]["c"]

            distinct = [r["p"] for r in node_rows if r["p"] is not None]

            print("\n================ VERDICT ================")
            print(f"distinct partitions: {len(distinct)} -> {distinct}")
            print(f"unpartitioned (NULL) nodes: {null_nodes}  edges: {null_edges}")
            print(f"cross-partition edges: {cross}  (MUST be 0)")

            if total_nodes == 0:
                print("RESULT: EMPTY GRAPH - ingest data first.")
            elif tagged_nodes == 0:
                print(
                    "RESULT: NOT PARTITIONED - no node carries __partition__.\n"
                    "        (flag off at ingest, ACL off, or data predates the "
                    "re-ingest.)"
                )
            elif null_nodes > 0 or null_edges > 0:
                print(
                    "RESULT: MIXED - some objects are partitioned, some are not.\n"
                    "        Stale pre-flag data is present. Run reset_clean.py + "
                    "re-ingest for a clean state."
                )
            elif cross > 0:
                print(
                    "RESULT: BROKEN - cross-partition edges exist; isolation is "
                    "violated. Investigate the adapter write path."
                )
            else:
                print(
                    "RESULT: PARTITIONED OK - every node/edge is tagged, no NULLs, "
                    "no cross-partition edges.\n"
                    "        Each ds_<dataset_id> bucket above is one isolated "
                    "dataset graph."
                )
    finally:
        driver.close()


if __name__ == "__main__":
    main()
