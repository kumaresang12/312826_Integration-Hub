"""Turbopuffer dataset-database handler for cognee multi-tenant access control.

When ``ENABLE_BACKEND_ACCESS_CONTROL=true`` cognee gives every dataset its own
``vector_database_name``. Turbopuffer isolates datasets via namespace prefixes
``{database_name}_{collection_name}`` inside the adapter.

Registered at startup via ``use_dataset_database_handler("turbopuffer", ...)`` in
``run_upstream_cognee.py``.
"""

from __future__ import annotations

from typing import Optional
from uuid import UUID

from cognee.infrastructure.databases.dataset_database_handler import (
    DatasetDatabaseHandlerInterface,
)
from cognee.infrastructure.databases.vector import get_vectordb_config
from cognee.infrastructure.databases.vector.create_vector_engine import (
    create_vector_engine,
)
from cognee.modules.users.models import DatasetDatabase, User
from cognee.shared.logging_utils import get_logger

from upstream_ext._turbopuffer_isolation import dataset_db_name

logger = get_logger("TurbopufferDatasetDatabaseHandler")


class TurbopufferDatasetDatabaseHandler(DatasetDatabaseHandlerInterface):
    """Maps each cognee dataset to a distinct Turbopuffer namespace prefix."""

    @classmethod
    async def create_dataset(cls, dataset_id: Optional[UUID], user: Optional[User]) -> dict:
        vector_config = get_vectordb_config()

        if vector_config.vector_db_provider != "turbopuffer":
            raise ValueError(
                "TurbopufferDatasetDatabaseHandler can only be used with the "
                f"'turbopuffer' vector database provider "
                f"(got '{vector_config.vector_db_provider}')."
            )

        db_name = dataset_db_name(dataset_id)

        engine = create_vector_engine(
            vector_db_provider="turbopuffer",
            vector_db_url=vector_config.vector_db_url,
            vector_db_name=db_name,
            vector_db_key=vector_config.vector_db_key or "",
        )
        await engine.create_database_if_missing()
        logger.info("Ensured Turbopuffer storage for dataset %s (token '%s')", dataset_id, db_name)

        return {
            "vector_database_provider": vector_config.vector_db_provider,
            "vector_database_url": vector_config.vector_db_url,
            "vector_database_key": vector_config.vector_db_key,
            "vector_database_name": db_name,
            "vector_dataset_database_handler": "turbopuffer",
        }

    @classmethod
    async def delete_dataset(cls, dataset_database: DatasetDatabase) -> None:
        engine = create_vector_engine(
            vector_db_provider=dataset_database.vector_database_provider,
            vector_db_url=dataset_database.vector_database_url,
            vector_db_name=dataset_database.vector_database_name,
            vector_db_key=dataset_database.vector_database_key or "",
        )
        await engine.prune()
        await engine.drop_database()
        logger.info(
            "Deleted Turbopuffer namespaces for dataset %s (token '%s')",
            getattr(dataset_database, "dataset_id", None),
            dataset_database.vector_database_name,
        )
