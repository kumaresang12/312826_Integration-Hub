"""
Kafka producer with Avro serialization for manifest events only.
Uses Schema Registry. Evolve manifest_event.avsc with optional fields only.
"""
import json
import logging
from typing import Dict, Any, Optional
from confluent_kafka import Producer
from confluent_kafka.schema_registry import SchemaRegistryClient
from confluent_kafka.schema_registry.avro import AvroSerializer
from confluent_kafka.schema_registry import SerializationContext, MessageField
from pathlib import Path

logger = logging.getLogger(__name__)


class KafkaProducer:
    """
    Kafka producer for manifest events (journey and step) on a single topic.
    """

    def __init__(
        self,
        bootstrap_servers: str = "localhost:9092",
        schema_registry_url: str = "http://localhost:8081",
        manifest_topic: str = "skyhigh.manifest.events.v1",
    ):
        self.bootstrap_servers = bootstrap_servers
        self.schema_registry_url = schema_registry_url
        self.manifest_topic = manifest_topic

        self.manifest_schema = self._load_schema("manifest_event.avsc")
        schema_registry_conf = {"url": schema_registry_url}
        self.schema_registry_client = SchemaRegistryClient(schema_registry_conf)
        self.manifest_serializer = AvroSerializer(
            self.schema_registry_client,
            self.manifest_schema,
        )
        producer_conf = {
            "bootstrap.servers": bootstrap_servers,
            "client.id": "skyhigh-manifest-event-producer",
            "acks": "1",
            "compression.type": "snappy",
            "linger.ms": 0,
            "batch.size": 16384,
            "max.in.flight.requests.per.connection": 1,
        }
        self.producer = Producer(producer_conf)
        logger.info(
            f"Kafka producer initialized: broker={bootstrap_servers}, "
            f"topic={manifest_topic}, schema_registry={schema_registry_url}"
        )

    def _load_schema(self, schema_file: str) -> str:
        current_file = Path(__file__).resolve()
        possible_paths = [
            current_file.parent.parent / "schemas" / schema_file,
            Path.cwd() / "kafka" / "schemas" / schema_file,
            Path.cwd() / "schemas" / schema_file,
        ]
        for schema_path in possible_paths:
            if schema_path.exists():
                with open(schema_path, "r") as f:
                    return f.read()
        raise FileNotFoundError(
            f"Schema file not found: {schema_file}. Searched: {[str(p) for p in possible_paths]}"
        )

    def _generate_key(self, event: Dict[str, Any]) -> str:
        c = event.get("correlation_ids", {})
        tenant_id = c.get("tenant_id", "unknown")
        journey_id = c.get("journey_id", "unknown")
        payload = event.get("payload", {})
        et = event.get("event_type", "")
        if et.startswith("step."):
            step_id = payload.get("step_id", "unknown")
            return f"{tenant_id}-{journey_id}-{step_id}"
        return f"{tenant_id}-{journey_id}"

    def _normalize_payload(self, p: Dict[str, Any]) -> Dict[str, Any]:
        """Ensure payload matches ManifestEventPayload; stringify result values."""
        result = p.get("result")
        result_map = None
        if result is not None and isinstance(result, dict):
            result_map = {str(k): str(v) for k, v in result.items()}
        
        # Normalize map fields (metadata, final_result, tool_params)
        metadata = p.get("metadata")
        metadata_map = None
        if metadata is not None and isinstance(metadata, dict):
            metadata_map = {str(k): str(v) for k, v in metadata.items()}
        
        final_result = p.get("final_result")
        final_result_map = None
        if final_result is not None and isinstance(final_result, dict):
            final_result_map = {str(k): str(v) for k, v in final_result.items()}
        
        tool_params = p.get("tool_params")
        tool_params_map = None
        if tool_params is not None and isinstance(tool_params, dict):
            tool_params_map = {str(k): str(v) for k, v in tool_params.items()}
        
        # Normalize array fields (executed_step_ids, execution_path)
        executed_step_ids = p.get("executed_step_ids")
        executed_step_ids_list = None
        if executed_step_ids is not None:
            if isinstance(executed_step_ids, list):
                executed_step_ids_list = [str(item) for item in executed_step_ids]
            elif isinstance(executed_step_ids, dict):
                # Handle case where it's a dict (keys() from executed_steps)
                executed_step_ids_list = [str(item) for item in executed_step_ids.keys()]
        
        execution_path = p.get("execution_path")
        execution_path_list = None
        if execution_path is not None and isinstance(execution_path, list):
            execution_path_list = [str(item) for item in execution_path]
        
        return {
            "plan_name": p.get("plan_name"),
            "plan_description": p.get("plan_description"),
            "step_count": p.get("step_count"),
            "total_duration_ms": p.get("total_duration_ms"),
            "steps_completed": p.get("steps_completed"),
            "error_message": p.get("error_message"),
            "failed_step_id": p.get("failed_step_id"),
            "step_id": p.get("step_id"),
            "step_name": p.get("step_name"),
            "action": p.get("action"),
            "step_index": p.get("step_index"),
            "duration_ms": p.get("duration_ms"),
            "result": result_map,
            "entry_step_id": p.get("entry_step_id"),
            "journey_version": p.get("journey_version"),
            "metadata": metadata_map,
            "executed_step_ids": executed_step_ids_list,
            "final_result": final_result_map,
            "steps_completed_before_failure": p.get("steps_completed_before_failure"),
            "execution_path": execution_path_list,
            "tool": p.get("tool"),
            "tool_params": tool_params_map,
            "step_kind": p.get("step_kind"),
            "next_step_id": p.get("next_step_id"),
            "edge_condition": p.get("edge_condition"),
            "error_type": p.get("error_type"),
            "retry_count": p.get("retry_count"),
        }

    def emit_manifest_event(self, event: Dict[str, Any]) -> None:
        """
        Emit a manifest event (journey or step) to skyhigh.manifest.events.v1.
        event: { event_type, timestamp, correlation_ids, journey_type?, payload }
        """
        try:
            key = self._generate_key(event)
            corr = event.get("correlation_ids", {})
            avro_event = {
                "event_type": event.get("event_type"),
                "timestamp": event.get("timestamp"),
                "correlation_ids": {
                    "tenant_id": corr.get("tenant_id", ""),
                    "journey_id": corr.get("journey_id", ""),
                    "workflow_run_id": corr.get("workflow_run_id", ""),
                    "trace_id": corr.get("trace_id", ""),
                },
                "journey_type": event.get("journey_type"),
                "payload": self._normalize_payload(event.get("payload", {})),
            }
            context = SerializationContext(self.manifest_topic, MessageField.VALUE)
            serialized = self.manifest_serializer(avro_event, context)
            self.producer.produce(
                topic=self.manifest_topic,
                key=key.encode("utf-8") if isinstance(key, str) else key,
                value=serialized,
                callback=self._delivery_callback,
            )
            self.producer.flush(timeout=0.1)
            logger.debug(
                f"Manifest event emitted: {event.get('event_type')} "
                f"(tenant={corr.get('tenant_id')}, journey={corr.get('journey_id')})"
            )
        except Exception as e:
            logger.error(f"Failed to emit manifest event: {e}", exc_info=True)
            raise

    def _delivery_callback(self, err, msg):
        if err is not None:
            logger.error(f"Message delivery failed: {err}")
        else:
            logger.debug(f"Message delivered to {msg.topic()} [{msg.partition()}] @ {msg.offset()}")

    def close(self):
        self.producer.flush(timeout=10)
        logger.info("Kafka producer closed")


def get_kafka_producer(
    bootstrap_servers: str = "localhost:9092",
    schema_registry_url: str = "http://localhost:8081",
    manifest_topic: Optional[str] = None,
) -> KafkaProducer:
    try:
        from kafka.config import kafka_config
        manifest_topic = manifest_topic or kafka_config.MANIFEST_EVENTS_TOPIC
    except ImportError:
        import os
        manifest_topic = manifest_topic or os.getenv("MANIFEST_EVENTS_TOPIC", "skyhigh.manifest.events.v1")
    return KafkaProducer(
        bootstrap_servers=bootstrap_servers,
        schema_registry_url=schema_registry_url,
        manifest_topic=manifest_topic,
    )
