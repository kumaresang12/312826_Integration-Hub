"""
Temporal Client Wrapper

Manages the Temporal client connection lifecycle.

Handles:
- Connection lifecycle (connect/disconnect)
- Exposing the raw SDK client for subclasses

This module lives in services/temporal_service/ so it can be shared
across any service (executor, planner, agent-matcher, etc.) that needs
to connect to the shared Temporal server.

Service-specific workflow interactions (e.g. starting JourneyExecutionWorkflow)
belong in each service's own temporal/ subpackage as a subclass of this wrapper.
"""

import logging

from temporalio.client import Client

logger = logging.getLogger(__name__)


class TemporalClientWrapper:
    """
    Generic Temporal SDK client wrapper.

    Handles connection management only.  Subclass this in each service's
    temporal/ directory to add workflow-specific operations.
    """

    def __init__(self) -> None:
        self._client: Client | None = None

    @property
    def is_connected(self) -> bool:
        """Check if the client is connected to Temporal."""
        return self._client is not None

    async def connect(
        self,
        host: str = "localhost",
        port: int = 7233,
        namespace: str = "default",
    ) -> None:
        """
        Connect to the Temporal server.

        Args:
            host: Temporal server hostname
            port: Temporal server gRPC port
            namespace: Temporal namespace
        """
        address = f"{host}:{port}"
        logger.info(f"Connecting to Temporal server at {address}, namespace={namespace}")

        self._client = await Client.connect(
            address,
            namespace=namespace,
        )

        logger.info(f"Connected to Temporal server at {address}")

    async def disconnect(self) -> None:
        """Disconnect from the Temporal server (no-op for SDK client, but clears reference)."""
        self._client = None
        logger.info("Temporal client disconnected")

    def _get_client(self) -> Client:
        """Get the connected client or raise."""
        if not self._client:
            raise RuntimeError(
                "Temporal client not connected. Call connect() first or set EXECUTOR_BACKEND=local."
            )
        return self._client
