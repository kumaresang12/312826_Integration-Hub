"""Neptune Analytics dataset-database handler for cognee access control.

Why this exists
===============
When ``ENABLE_BACKEND_ACCESS_CONTROL=true`` cognee enforces per-dataset data
isolation by giving every dataset its OWN backing graph database. The wiring
point is the *dataset-database handler*: ``get_or_create_dataset_database`` looks
up ``supported_dataset_database_handlers[GRAPH_DATASET_DATABASE_HANDLER]`` and
calls ``handler.create_dataset(dataset_id, user)`` once per dataset, persisting
the returned connection dict as a ``DatasetDatabase`` row. Per-dataset routing
(``set_database_global_context_variables``) then rebuilds the graph engine from
that row.

cognee core only ships graph handlers for ``ladybug`` / ``kuzu`` / ``postgres``
and ``neo4j_aura_dev`` - there is no ``neptune_analytics`` handler, so with
``GRAPH_DATABASE_PROVIDER=neptune_analytics`` and access control ON,
``multi_user_support_possible()`` raises (no matching handler, and
``neptune_analytics`` is not in ``GRAPH_DBS_WITH_MULTI_USER_SUPPORT``). This
handler fills that gap so Milvus per-dataset VECTOR isolation keeps working with
ACL on while the graph lives in Neptune Analytics.

Isolation model (shared graph + logical partition)
==================================================
A Neptune Analytics graph is a single managed AWS resource addressed by its
graph id (``g-...``); there is no concept of per-tenant sub-databases. Every
dataset therefore maps to the SAME graph id/URL and physically co-mingles in one
Neptune Analytics graph.

To still isolate datasets, this handler emits a DISTINCT
``graph_database_name = ds_<dataset_id>`` per dataset when
``GRAPH_DATASET_PARTITION`` is enabled. That name flows to the graph factory as
``database_name`` and is picked up by ``PartitionedNeptuneAnalyticsAdapter`` as
its ``__partition__`` value, which stamps/filters every node and edge by dataset
(see ``neptune_partition_adapter.py``). When partitioning is off the handler is a
strict PASS-THROUGH (shared name) and behaviour matches the legacy shared graph.
``delete_dataset`` is a no-op here (dropping a whole shared graph for one dataset
would be wrong); reset the graph out-of-band if you need a clean slate.

Registered at startup via ``use_dataset_database_handler("neptune_analytics", ...)``
in ``run_upstream_cognee.py``
(``_apply_neptune_analytics_dataset_database_handler_patch``).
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

logger = get_logger("NeptuneAnalyticsDatasetDatabaseHandler")

_PARTITION_ENABLED = os.getenv("GRAPH_DATASET_PARTITION", "").strip().lower() in (
    "1",
    "true",
    "yes",
    "on",
)


class NeptuneAnalyticsDatasetDatabaseHandler(DatasetDatabaseHandlerInterface):
    """Maps every cognee dataset onto one shared Neptune Analytics graph."""

    @classmethod
    async def create_dataset(cls, dataset_id: Optional[UUID], user: Optional[User]) -> dict:
        graph_config = get_graph_config()

        if graph_config.graph_database_provider != "neptune_analytics":
            raise ValueError(
                "NeptuneAnalyticsDatasetDatabaseHandler can only be used with the "
                "'neptune_analytics' graph database provider (got "
                f"'{graph_config.graph_database_provider}')."
            )

        # A Neptune Analytics graph is a single managed resource, so every
        # dataset resolves to the same graph URL (neptune-graph://g-...). The
        # graph id carried by the URL is what create_graph_engine uses.
        graph_url = graph_config.graph_database_url

        # When partitioning is enabled, hand back a DISTINCT logical name per
        # dataset. This becomes ``database_name`` at the graph factory and the
        # ``__partition__`` value inside PartitionedNeptuneAnalyticsAdapter, so a
        # single shared Neptune graph is logically split per dataset. Without a
        # dataset_id (or with partitioning off) fall back to the shared label.
        if _PARTITION_ENABLED and dataset_id is not None:
            graph_name = f"ds_{dataset_id}"
            logger.info(
                "Mapping dataset %s to partition '%s' on the shared Neptune "
                "Analytics graph at %s",
                dataset_id,
                graph_name,
                graph_url,
            )
        else:
            graph_name = graph_config.graph_database_name or graph_url or "neptune_analytics"
            logger.info(
                "Mapping dataset %s to the shared Neptune Analytics graph at %s "
                "(no partition)",
                dataset_id,
                graph_url,
            )

        return {
            "graph_database_name": graph_name,
            "graph_database_url": graph_url,
            "graph_database_provider": "neptune_analytics",
            "graph_database_key": graph_config.graph_database_key or "",
            "graph_dataset_database_handler": "neptune_analytics",
            # AWS auth is resolved by the botocore default credential chain
            # (env / profile / role) inside NeptuneAnalyticsAdapter, so we store
            # no secrets here.
            "graph_database_connection_info": {},
        }

    @classmethod
    async def delete_dataset(cls, dataset_database: DatasetDatabase) -> None:
        # All datasets share one Neptune Analytics graph; deleting the graph for
        # a single dataset would destroy everyone's data. No-op (matches the
        # shared-graph contract used for Memgraph). Reset out-of-band if needed.
        logger.info(
            "delete_dataset is a no-op for the shared Neptune Analytics graph "
            "(graph left intact)"
        )
        return None
