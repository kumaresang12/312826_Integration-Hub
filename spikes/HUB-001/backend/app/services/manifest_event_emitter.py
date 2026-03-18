"""
Manifest event emitter: adapter from workflow/activity to Kafka.
Emits to skyhigh.manifest.events.v1 only. Catches and logs on failure; never raises.
"""
import json
import logging
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)

KAFKA_AVAILABLE = None
kafka_config = None
_get_kafka_producer = None


def emit(
    correlation_ids: Dict[str, str],
    event_type: str,
    journey_type: Optional[str],
    payload: Dict[str, Any],
) -> None:
    """
    Emit a manifest event. Builds {event_type, timestamp, correlation_ids, journey_type, payload}
    and sends via Kafka. On Kafka error, logs and returns; never raises.
    """
    global KAFKA_AVAILABLE, kafka_config, _get_kafka_producer
    try:
        event = {
            "event_type": event_type,
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "correlation_ids": correlation_ids,
            "journey_type": journey_type,
            "payload": payload,
        }
        if KAFKA_AVAILABLE is None:
            _lazy_init_kafka()
        if KAFKA_AVAILABLE and kafka_config and getattr(kafka_config, "KAFKA_ENABLED", True) and _get_kafka_producer:
            try:
                producer = _get_kafka_producer(
                    bootstrap_servers=kafka_config.KAFKA_BOOTSTRAP_SERVERS,
                    schema_registry_url=kafka_config.SCHEMA_REGISTRY_URL,
                    manifest_topic=getattr(kafka_config, "MANIFEST_EVENTS_TOPIC", "skyhigh.manifest.events.v1"),
                )
                producer.emit_manifest_event(event)
                logger.debug(f"Manifest event emitted: {event_type}")
                return
            except Exception as e:
                logger.warning(f"Failed to emit manifest event to Kafka: {e}")
        logger.info(f"MANIFEST_EVENT: {event_type}", extra={"event": event})
        logger.debug(f"MANIFEST_EVENT_JSON: {json.dumps(event, default=str)}")
    except Exception as e:
        logger.error(f"Manifest event emit error: {e}", exc_info=True)


def _lazy_init_kafka() -> None:
    global KAFKA_AVAILABLE, kafka_config, _get_kafka_producer
    try:
        current_file = Path(__file__).resolve()
        cwd = Path.cwd()
        possible_paths = [
            # Check Docker volume mount first
            Path("/kafka"),
            # Then check relative paths
            current_file.parent.parent.parent.parent.parent / "kafka",
            cwd.parent / "kafka",
            cwd.parent.parent / "kafka",
            cwd / "kafka",
        ]
        search_path = current_file.parent
        for _ in range(6):
            possible_paths.append(search_path / "kafka")
            if search_path.parent == search_path:
                break
            search_path = search_path.parent
        search_path = cwd
        for _ in range(6):
            possible_paths.append(search_path / "kafka")
            if search_path.parent == search_path:
                break
            search_path = search_path.parent
        kafka_dir = None
        for path in possible_paths:
            if path.exists() and path.is_dir() and (path / "producer" / "kafka_producer.py").exists():
                kafka_dir = path
                break
        if not kafka_dir:
            raise ImportError(f"Kafka dir not found. Searched: {list(set(possible_paths))[:8]}")
        kafka_parent = str(kafka_dir.parent)
        if kafka_parent not in sys.path:
            sys.path.insert(0, kafka_parent)
        kafka_config_file = kafka_dir / "config.py"
        kafka_producer_file = kafka_dir / "producer" / "kafka_producer.py"
        import importlib.util
        spec = importlib.util.spec_from_file_location("kafka_config", kafka_config_file)
        cfg = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cfg)
        kafka_config = cfg.kafka_config
        spec = importlib.util.spec_from_file_location("kafka_producer", kafka_producer_file)
        prod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(prod)
        def _create(bootstrap_servers: str, schema_registry_url: str, manifest_topic: Optional[str] = None):
            return prod.get_kafka_producer(
                bootstrap_servers=bootstrap_servers,
                schema_registry_url=schema_registry_url,
                manifest_topic=manifest_topic or getattr(kafka_config, "MANIFEST_EVENTS_TOPIC", "skyhigh.manifest.events.v1"),
            )

        _get_kafka_producer = _create
        KAFKA_AVAILABLE = True
        logger.info("Manifest Kafka producer loaded")
    except Exception as e:
        KAFKA_AVAILABLE = False
        kafka_config = None
        logger.warning(f"Kafka not available for manifest events: {e}")
