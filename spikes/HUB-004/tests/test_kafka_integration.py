"""
Integration tests for Kafka manifest events (skyhigh.manifest.events.v1).
Tests emit_manifest_event, correlation IDs, and Control Tower consumer.
"""
import pytest
import time
from typing import Dict, Any
from kafka.producer.kafka_producer import KafkaProducer, get_kafka_producer
from kafka.consumer.control_tower_consumer import ControlTowerConsumer
from kafka.config import kafka_config

TEST_TENANT_ID = "test-tenant-001"
TEST_JOURNEY_ID = "test-journey-001"
TEST_WORKFLOW_RUN_ID = "test-workflow-run-001"
TEST_TRACE_ID = "test-trace-001"


@pytest.fixture
def kafka_producer():
    producer = get_kafka_producer(
        bootstrap_servers=kafka_config.KAFKA_BOOTSTRAP_SERVERS,
        schema_registry_url=kafka_config.SCHEMA_REGISTRY_URL,
    )
    yield producer
    producer.close()


@pytest.fixture
def consumed_events():
    events = []

    def handler(event: Dict[str, Any], topic: str):
        events.append((event, topic))

    return events, handler


@pytest.fixture
def kafka_consumer(consumed_events):
    _, handler = consumed_events
    consumer = ControlTowerConsumer(
        bootstrap_servers=kafka_config.KAFKA_BOOTSTRAP_SERVERS,
        schema_registry_url=kafka_config.SCHEMA_REGISTRY_URL,
        manifest_topic=kafka_config.MANIFEST_EVENTS_TOPIC,
        consumer_group_id="test-consumer-group",
        event_handler=handler,
    )
    yield consumer
    consumer.close()


def corr() -> Dict[str, str]:
    return {
        "tenant_id": TEST_TENANT_ID,
        "journey_id": TEST_JOURNEY_ID,
        "workflow_run_id": TEST_WORKFLOW_RUN_ID,
        "trace_id": TEST_TRACE_ID,
    }


def test_manifest_journey_event(kafka_producer, kafka_consumer, consumed_events):
    events, _ = consumed_events
    ev = {
        "event_type": "journey.started",
        "timestamp": "2025-01-08T10:00:00Z",
        "correlation_ids": corr(),
        "journey_type": "linear",
        "payload": {"plan_name": "Test Plan", "plan_description": "Test", "step_count": 3},
    }
    kafka_producer.emit_manifest_event(ev)
    time.sleep(2)
    for _ in range(5):
        kafka_consumer.consume(timeout=1.0)
    assert len(events) > 0
    found = [e for e, t in events if e.get("event_type") == "journey.started"]
    assert len(found) > 0
    e = found[0]
    assert e["correlation_ids"]["tenant_id"] == TEST_TENANT_ID
    assert e["correlation_ids"]["journey_id"] == TEST_JOURNEY_ID
    assert e.get("payload", {}).get("plan_name") == "Test Plan"
    assert e.get("payload", {}).get("step_count") == 3


def test_manifest_step_event(kafka_producer, kafka_consumer, consumed_events):
    events, _ = consumed_events
    ev = {
        "event_type": "step.started",
        "timestamp": "2025-01-08T10:00:01Z",
        "correlation_ids": corr(),
        "journey_type": "linear",
        "payload": {"step_id": "step-001", "step_name": "Test Step", "action": "initialize", "step_index": 0},
    }
    kafka_producer.emit_manifest_event(ev)
    time.sleep(2)
    for _ in range(5):
        kafka_consumer.consume(timeout=1.0)
    assert len(events) > 0
    found = [e for e, t in events if e.get("event_type") == "step.started"]
    assert len(found) > 0
    e = found[0]
    assert e["correlation_ids"]["tenant_id"] == TEST_TENANT_ID
    assert e.get("payload", {}).get("step_id") == "step-001"
    assert e.get("payload", {}).get("action") == "initialize"


def test_correlation_ids_preserved(kafka_producer, kafka_consumer, consumed_events):
    events, _ = consumed_events
    c = corr()
    for et, pl in [
        ("journey.started", {"plan_name": "Test", "step_count": 2}),
        ("step.started", {"step_id": "s1", "step_name": "S1", "action": "load", "step_index": 0}),
        ("step.completed", {"step_id": "s1", "step_name": "S1", "action": "load", "duration_ms": 100.5, "result": {"ok": "1"}}),
    ]:
        kafka_producer.emit_manifest_event({"event_type": et, "timestamp": "2025-01-08T10:00:00Z", "correlation_ids": c, "journey_type": "linear", "payload": pl})
    time.sleep(3)
    for _ in range(10):
        kafka_consumer.consume(timeout=1.0)
    assert len(events) >= 3
    for e, _ in events:
        assert e["correlation_ids"]["tenant_id"] == TEST_TENANT_ID
        assert e["correlation_ids"]["journey_id"] == TEST_JOURNEY_ID


def test_latency(kafka_producer, kafka_consumer, consumed_events):
    events, _ = consumed_events
    start = time.time()
    kafka_producer.emit_manifest_event({
        "event_type": "step.started",
        "timestamp": "2025-01-08T10:00:00Z",
        "correlation_ids": corr(),
        "journey_type": "linear",
        "payload": {"step_id": "step-lat", "step_name": "Lat", "action": "test", "step_index": 0},
    })
    consumed = False
    for _ in range(10):
        ev = kafka_consumer.consume(timeout=1.0)
        if ev and ev.get("payload", {}).get("step_id") == "step-lat":
            consumed = True
            break
    assert consumed
    assert (time.time() - start) < 5.0
