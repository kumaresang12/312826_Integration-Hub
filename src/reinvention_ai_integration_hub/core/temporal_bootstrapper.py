"""
Temporal executor bootstrap and shutdown.

Encapsulates the startup/shutdown lifecycle for the Temporal client and
embedded worker, removing module-level globals from app.py.
"""

import logging
import os

logger = logging.getLogger(__name__)


class TemporalBootstrapper:
    """Manages Temporal client + embedded worker lifecycle."""

    def __init__(self) -> None:
        self._client_wrapper = None
        self._worker = None

    @property
    def client(self):
        return self._client_wrapper

    @property
    def is_enabled(self) -> bool:
        return os.getenv("EXECUTOR_BACKEND", "local").lower() == "temporal"

    async def bootstrap(self) -> None:
        """Connect the Temporal client and start the embedded worker."""
        if not self.is_enabled:
            logger.info(
                f"Executor backend: {os.getenv('EXECUTOR_BACKEND', 'local')} "
                "(Temporal disabled)"
            )
            return

        try:
            from executor.temporal import EmbeddedTemporalWorker
            from executor.temporal.client import ExecutorTemporalClient

            # 1. Connect the Temporal client
            self._client_wrapper = ExecutorTemporalClient()
            temporal_host = os.getenv("EXECUTOR_TEMPORAL_ADDRESS", "localhost:7233")
            host, _, port_str = temporal_host.partition(":")
            port = int(port_str) if port_str else 7233
            namespace = os.getenv("EXECUTOR_TEMPORAL_NAMESPACE", "default")
            await self._client_wrapper.connect(
                host=host, port=port, namespace=namespace
            )

            # 2. Discover tenant IDs for per-tenant task queues
            tenant_ids: list[str] = []
            try:
                from repositories.tenant_config_repository import TenantConfigRepository

                repo = TenantConfigRepository()
                if hasattr(repo, "get_all_tenant_ids"):
                    tenant_ids = repo.get_all_tenant_ids()
                elif hasattr(repo, "get_all_tenants"):
                    tenant_ids = [t.tenant_id for t in repo.get_all_tenants()]
                else:
                    logger.info(
                        "TenantConfigRepository has no listing method – "
                        "using default task queue only"
                    )
            except Exception as e:
                logger.warning(f"Could not load tenant IDs for task queues: {e}")

            # 3. Start the embedded worker
            self._worker = EmbeddedTemporalWorker()
            await self._worker.start(
                client=self._client_wrapper._client,
                tenant_ids=tenant_ids or None,
            )

            # Register singletons in temporal_service so any consumer can retrieve them
            from services.temporal_service import (
                set_temporal_client,
                set_temporal_worker,
            )

            set_temporal_client(self._client_wrapper)
            set_temporal_worker(self._worker)

            logger.info("Temporal executor initialised (client + worker running)")

        except Exception as e:
            logger.error(f"Failed to start Temporal executor: {e}", exc_info=True)
            logger.warning("Falling back to local executor")

    async def shutdown(self) -> None:
        """Stop the worker and disconnect the client."""
        if self._worker and self._worker.is_running:
            logger.info("Shutting down Temporal worker...")
            await self._worker.stop()

        if self._client_wrapper and self._client_wrapper.is_connected:
            logger.info("Disconnecting Temporal client...")
            await self._client_wrapper.disconnect()
