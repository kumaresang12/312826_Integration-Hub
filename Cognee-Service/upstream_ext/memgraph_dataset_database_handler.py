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

Isolation model (shared graph)
==============================
Memgraph Community edition is single-database (no per-tenant databases like
Neo4j Enterprise / Milvus), so this handler is a PASS-THROUGH: every dataset
maps to the SAME shared Memgraph instance configured globally
(``GRAPH_DATABASE_URL`` + credentials). ``create_dataset`` returns that shared
connection verbatim; ``delete_dataset`` is a no-op (we cannot drop a single
dataset's slice of a shared graph). All datasets therefore co-mingle in one
graph - an accepted limitation for this deployment. To wipe the graph use
``scripts/reset_clean.py`` (``MATCH (n) DETACH DELETE n``).

Registered at startup via ``use_dataset_database_handler("memgraph", ...)`` in
``run_upstream_cognee.py`` (``_apply_memgraph_dataset_database_handler_patch``).
"""

from __future__ import annotations

from typing import Optional
from uuid import UUID

from cognee.infrastructure.databases.dataset_database_handler import (
    DatasetDatabaseHandlerInterface,
)
from cognee.infrastructure.databases.graph import get_graph_config
from cognee.modules.users.models import DatasetDatabase, User
from cognee.shared.logging_utils import get_logger

logger = get_logger("MemgraphDatasetDatabaseHandler")


class MemgraphDatasetDatabaseHandler(DatasetDatabaseHandlerInterface):
    """Maps every cognee dataset to one shared Memgraph instance (pass-through)."""

    @classmethod
    async def create_dataset(cls, dataset_id: Optional[UUID], user: Optional[User]) -> dict:
        graph_config = get_graph_config()

        if graph_config.graph_database_provider != "memgraph":
            raise ValueError(
                "MemgraphDatasetDatabaseHandler can only be used with the 'memgraph' "
                f"graph database provider (got '{graph_config.graph_database_provider}')."
            )

        # Single shared graph: every dataset resolves to the same connection.
        logger.info(
            "Mapping dataset %s to the shared Memgraph instance at %s",
            dataset_id,
            graph_config.graph_database_url,
        )

        return {
            "graph_database_name": graph_config.graph_database_name or "memgraph",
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
        # Shared single-database graph: a dataset's data cannot be dropped in
        # isolation, so deletion is intentionally a no-op. Use reset_clean.py
        # to wipe the whole Memgraph graph when needed.
        logger.info(
            "delete_dataset is a no-op for the shared Memgraph instance "
            "(graph '%s' left intact)",
            getattr(dataset_database, "graph_database_name", "memgraph"),
        )
        return None
