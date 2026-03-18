"""
Control Tower consumer - consumes manifest events only from skyhigh.manifest.events.v1.
Validates correlation IDs and logs event_type, journey_type, and payload.
"""
import json
import logging
import signal
import sys
from typing import Dict, Any, Optional, Callable
from confluent_kafka import Consumer, KafkaError, KafkaException
from confluent_kafka.schema_registry import SchemaRegistryClient
from confluent_kafka.schema_registry.avro import AvroDeserializer
from confluent_kafka.schema_registry import SerializationContext, MessageField

logger = logging.getLogger(__name__)


class ControlTowerConsumer:
    """
    Control Tower consumer for manifest events (journey and step from compiled manifests).
    Subscribes only to skyhigh.manifest.events.v1.
    """

    def __init__(
        self,
        bootstrap_servers: str = "localhost:9092",
        schema_registry_url: str = "http://localhost:8081",
        manifest_topic: str = "skyhigh.manifest.events.v1",
        consumer_group_id: str = "control-tower-consumer",
        event_handler: Optional[Callable[[Dict[str, Any], str], None]] = None,
    ):
        self.bootstrap_servers = bootstrap_servers
        self.schema_registry_url = schema_registry_url
        self.manifest_topic = manifest_topic
        self.consumer_group_id = consumer_group_id
        self.event_handler = event_handler
        self.running = False

        consumer_conf = {
            "bootstrap.servers": bootstrap_servers,
            "group.id": consumer_group_id,
            "auto.offset.reset": "earliest",
            "enable.auto.commit": True,
            "auto.commit.interval.ms": 1000,
            "session.timeout.ms": 30000,
            "max.poll.interval.ms": 300000,
        }
        self.schema_registry_client = SchemaRegistryClient({"url": schema_registry_url})
        self.avro_deserializer = AvroDeserializer(self.schema_registry_client)
        self.consumer = Consumer(consumer_conf)
        self.consumer.subscribe([manifest_topic])

        logger.info(
            f"Control Tower consumer initialized: broker={bootstrap_servers}, "
            f"topic={manifest_topic}, group={consumer_group_id}"
        )

    def _validate_correlation_ids(self, event: Dict[str, Any]) -> bool:
        correlation_ids = event.get("correlation_ids", {})
        required = ["tenant_id", "journey_id", "workflow_run_id", "trace_id"]
        missing = [k for k in required if not correlation_ids.get(k)]
        if missing:
            logger.warning(f"Missing correlation IDs: {missing}. event_type={event.get('event_type')}")
            return False
        return True

    def _handle_event(self, event: Dict[str, Any], topic: str) -> None:
        if not self._validate_correlation_ids(event):
            return
        c = event["correlation_ids"]
        journey_type = event.get("journey_type")
        log_extra = f" | journey_type={journey_type}" if journey_type else ""
        logger.info(
            f"Control Tower received: {event.get('event_type')} from {topic} | "
            f"tenant_id={c['tenant_id']} | journey_id={c['journey_id']} | "
            f"workflow_run_id={c['workflow_run_id']} | trace_id={c['trace_id']}{log_extra}"
        )
        # Log payload at INFO level for visibility (filter out null fields for cleaner output)
        payload = event.get('payload', {})
        if payload:
            # Filter out null/None values for cleaner logs
            filtered_payload = {k: v for k, v in payload.items() if v is not None}
            if filtered_payload:
                logger.info(f"Payload: {json.dumps(filtered_payload, default=str, indent=2)}")
            else:
                logger.info("Payload: (empty)")
        if self.event_handler:
            try:
                self.event_handler(event, topic)
            except Exception as e:
                logger.error(f"Event handler error: {e}", exc_info=True)

    def consume(self, timeout: float = 1.0) -> Optional[Dict[str, Any]]:
        try:
            msg = self.consumer.poll(timeout=timeout)
            if msg is None:
                return None
            if msg.error():
                if msg.error().code() == KafkaError._PARTITION_EOF:
                    return None
                raise KafkaException(msg.error())
            topic = msg.topic()
            context = SerializationContext(topic, MessageField.VALUE)
            event = self.avro_deserializer(msg.value(), context)
            self._handle_event(event, topic)
            return event
        except Exception as e:
            logger.error(f"Error consuming: {e}", exc_info=True)
            return None

    def start(self) -> None:
        self.running = True
        logger.info("Control Tower consumer started. Press Ctrl+C to stop.")
        try:
            while self.running:
                self.consume(timeout=1.0)
        except KeyboardInterrupt:
            self.stop()
        except Exception as e:
            logger.error(f"Consumer error: {e}", exc_info=True)
            self.stop()

    def stop(self) -> None:
        self.running = False
        self.consumer.close()
        logger.info("Control Tower consumer stopped")

    def close(self) -> None:
        self.stop()


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
    from pathlib import Path
    import importlib.util
    kafka_dir = Path(__file__).parent.parent
    config_path = kafka_dir / "config.py"
    spec = importlib.util.spec_from_file_location("kafka_config", config_path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    kafka_config = mod.kafka_config

    consumer = ControlTowerConsumer(
        bootstrap_servers=kafka_config.KAFKA_BOOTSTRAP_SERVERS,
        schema_registry_url=kafka_config.SCHEMA_REGISTRY_URL,
        manifest_topic=kafka_config.MANIFEST_EVENTS_TOPIC,
        consumer_group_id=kafka_config.CONSUMER_GROUP_ID,
    )

    def on_signal(sig, frame):
        consumer.stop()
        sys.exit(0)

    signal.signal(signal.SIGINT, on_signal)
    signal.signal(signal.SIGTERM, on_signal)
    consumer.start()


if __name__ == "__main__":
    main()
