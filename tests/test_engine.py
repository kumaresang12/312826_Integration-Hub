"""Tests for Integration Engine."""

import pytest

from reinvention_ai_integration_hub.core.engine import IntegrationEngine
from reinvention_ai_integration_hub.core.connection import ConnectionConfig
from reinvention_ai_integration_hub.models.types import ConnectionStatus


@pytest.fixture
def engine() -> IntegrationEngine:
    """Create an integration engine instance."""
    return IntegrationEngine()


@pytest.mark.asyncio
async def test_register_connection(engine: IntegrationEngine) -> None:
    """Test registering a connection."""
    config = ConnectionConfig(base_url="https://api.example.com")
    connection = await engine.register_connection(
        id="test-conn",
        name="Test Connection",
        connection_type="rest",
        config=config,
    )

    assert connection.id == "test-conn"
    assert connection.name == "Test Connection"
    assert connection.status == ConnectionStatus.PENDING


@pytest.mark.asyncio
async def test_get_connection(engine: IntegrationEngine) -> None:
    """Test getting a connection."""
    config = ConnectionConfig(base_url="https://api.example.com")
    await engine.register_connection(
        id="test-conn",
        name="Test Connection",
        connection_type="rest",
        config=config,
    )

    connection = engine.get_connection("test-conn")
    assert connection is not None
    assert connection.id == "test-conn"


@pytest.mark.asyncio
async def test_get_nonexistent_connection(engine: IntegrationEngine) -> None:
    """Test getting a nonexistent connection."""
    connection = engine.get_connection("nonexistent")
    assert connection is None


@pytest.mark.asyncio
async def test_remove_connection(engine: IntegrationEngine) -> None:
    """Test removing a connection."""
    config = ConnectionConfig(base_url="https://api.example.com")
    await engine.register_connection(
        id="test-conn",
        name="Test Connection",
        connection_type="rest",
        config=config,
    )

    result = await engine.remove_connection("test-conn")
    assert result is True
    assert engine.get_connection("test-conn") is None


@pytest.mark.asyncio
async def test_event_handler(engine: IntegrationEngine) -> None:
    """Test event handling."""
    from reinvention_ai_integration_hub.models.types import IntegrationEventType

    events_received: list = []

    def handler(event):
        events_received.append(event)

    engine.on(IntegrationEventType.CONNECTION_CREATED, handler)

    config = ConnectionConfig(base_url="https://api.example.com")
    await engine.register_connection(
        id="test-conn",
        name="Test Connection",
        connection_type="rest",
        config=config,
    )

    assert len(events_received) == 1
    assert events_received[0].type == IntegrationEventType.CONNECTION_CREATED

