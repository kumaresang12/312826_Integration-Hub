"""Memgraph dataset-database handler for cognee multi-tenant access control.

Why this exists
===============
When ``ENABLE_BACKEND_ACCESS_CONTROL=true`` cognee enforces per-dataset data
isolation by giving every dataset its OWN backing database. The wiring point
is the *dataset-database handler*: ``get_or_create_dataset_database`` looks up
``supported_dataset_database_handlers[GRAPH_DATASET_DATABASE_HANDLER]`` and
calls ``handler.create_dataset(dataset_id, user)`` once per dataset, storing
the returned connection dict as a ``DatasetDatabase`` row. Per-dataset routing
(``set_database_global_context_variables``) then builds the graph engine from
that row.

cognee core only ships graph handlers for ``ladybug`` / ``kuzu`` / ``postgres``
and ``neo4j_aura_dev`` - there is no ``memgraph`` handler, so
``multi_user_support_possible()`` raises
``EnvironmentError: The selected graph dataset to database handler does not
work with the configured graph database provider`` and access control cannot be
enabled with Memgraph. This handler fills that gap so Milvus per-dataset VECTOR
isolation keeps working with ACL on.

Isolation model (shared graph + logical partitions)
===================================================
Memgraph Community edition is single-database (no per-tenant databases like
Neo4j Enterprise / Milvus), so a single physical graph is always shared. Two
modes are supported:

* Default (``GRAPH_DATASET_PARTITION`` unset/false) - PASS-THROUGH: every
  dataset maps to the SAME ``graph_database_name`` and all data co-mingles in
  one graph. ``delete_dataset`` is a no-op. Use ``scripts/reset_clean.py`` to
  wipe everything.

* Logical partitioning (``GRAPH_DATASET_PARTITION=true``) - this handler hands
  each dataset a DISTINCT ``graph_database_name`` of ``ds_<dataset_id>``. That
  string is forwarded to ``MemgraphAdapter`` (as ``database_name`` /
  ``graph_database_name``) which stamps every node/edge with a ``__partition__``
  property equal to that name and filters every query on it. The physical graph
  is still one instance, but datasets are logically isolated.
  ``delete_dataset`` then performs a real, partition-scoped
  ``MATCH (n {__partition__: ...}) DETACH DELETE n``.

Note: per-dataset routing only happens when cognee builds the graph engine from
the stored ``DatasetDatabase`` row, i.e. with ``ENABLE_BACKEND_ACCESS_CONTROL``
on. Without ACL every dataset uses the global ``graph_database_name`` and the
partition collapses to a single bucket (effectively the legacy shared graph).

Registered at startup via ``use_dataset_database_handler("memgraph", ...)`` in
``run_upstream_cognee.py`` (``_apply_memgraph_dataset_database_handler_patch``).
"""

from __future__ import annotations

import os
from typing import Optional
from uuid import UUID

from cognee.infrastructure.databases.dataset_database_handler import (
    DatasetDatabaseHandlerInterface,
)
from cognee.infrastructure.databases.graph import get_graph_config
from cognee.modules.users.models import DatasetDatabase, User
from cognee.shared.logging_utils import get_logger

logger = get_logger("MemgraphDatasetDatabaseHandler")

# Mirror the flag read by MemgraphAdapter so create/delete agree on the mode.
_PARTITION_ENABLED = os.getenv("GRAPH_DATASET_PARTITION", "").strip().lower() in (
    "1",
    "true",
    "yes",
    "on",
)


class MemgraphDatasetDatabaseHandler(DatasetDatabaseHandlerInterface):
    """Maps cognee datasets onto one shared Memgraph instance.

    Pass-through by default; logical per-dataset partitions when
    ``GRAPH_DATASET_PARTITION`` is enabled.
    """

    @classmethod
    async def create_dataset(cls, dataset_id: Optional[UUID], user: Optional[User]) -> dict:
        graph_config = get_graph_config()

        if graph_config.graph_database_provider != "memgraph":
            raise ValueError(
                "MemgraphDatasetDatabaseHandler can only be used with the 'memgraph' "
                f"graph database provider (got '{graph_config.graph_database_provider}')."
            )

        # Logical partition: hand each dataset a distinct name (ds_<dataset_id>)
        # that the adapter turns into a __partition__ tag. Falls back to the
        # shared global name when partitioning is off or no dataset id is given.
        if _PARTITION_ENABLED and dataset_id is not None:
            graph_database_name = f"ds_{dataset_id}"
            logger.info(
                "Mapping dataset %s to Memgraph partition '%s' (shared instance at %s)",
                dataset_id,
                graph_database_name,
                graph_config.graph_database_url,
            )
        else:
            graph_database_name = graph_config.graph_database_name or "memgraph"
            logger.info(
                "Mapping dataset %s to the shared Memgraph instance at %s",
                dataset_id,
                graph_config.graph_database_url,
            )

        return {
            "graph_database_name": graph_database_name,
            "graph_database_url": graph_config.graph_database_url,
            "graph_database_provider": "memgraph",
            "graph_database_key": graph_config.graph_database_key or "",
            "graph_dataset_database_handler": "memgraph",
            "graph_database_connection_info": {
                "graph_database_username": graph_config.graph_database_username or "",
                "graph_database_password": graph_config.graph_database_password or "",
                "graph_database_host": graph_config.graph_database_host or "",
                "graph_database_port": graph_config.graph_database_port or "",
            },
        }

    @classmethod
    async def delete_dataset(cls, dataset_database: DatasetDatabase) -> None:
        graph_database_name = getattr(dataset_database, "graph_database_name", None)

        # Only a real per-dataset partition can be deleted in isolation. The
        # shared global name (no "ds_" prefix) means legacy co-mingled data, so
        # we keep the historical no-op there.
        if not (_PARTITION_ENABLED and graph_database_name and str(graph_database_name).startswith("ds_")):
            logger.info(
                "delete_dataset is a no-op for the shared Memgraph instance "
                "(graph '%s' left intact)",
                graph_database_name or "memgraph",
            )
            return None

        graph_config = get_graph_config()
        try:
            from upstream_ext.memgraph_adapter import MemgraphAdapter
        except Exception as exc:  # pragma: no cover - import guard
            logger.error("Could not import MemgraphAdapter for partition delete: %s", exc)
            return None

        # Build an adapter bound to this partition and drop only its slice.
        adapter = MemgraphAdapter(
            graph_database_url=graph_config.graph_database_url,
            graph_database_username=graph_config.graph_database_username,
            graph_database_password=graph_config.graph_database_password,
            database_name=str(graph_database_name),
        )
        try:
            await adapter.delete_graph()
            logger.info(
                "Deleted Memgraph partition '%s' (nodes + edges)",
                graph_database_name,
            )
        except Exception as exc:
            logger.error("Failed to delete Memgraph partition '%s': %s", graph_database_name, exc)
        finally:
            close = getattr(getattr(adapter, "driver", None), "close", None)
            if close is not None:
                try:
                    await close()
                except Exception:
                    pass
        return None
