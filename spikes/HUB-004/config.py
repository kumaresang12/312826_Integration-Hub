"""
Kafka configuration
"""
import os
from typing import Optional


class KafkaConfig:
    """Kafka configuration settings"""
    
    # Kafka broker settings
    KAFKA_BOOTSTRAP_SERVERS: str = os.getenv(
        "KAFKA_BOOTSTRAP_SERVERS",
        "localhost:9092"
    )
    
    # Schema Registry settings
    SCHEMA_REGISTRY_URL: str = os.getenv(
        "SCHEMA_REGISTRY_URL",
        "http://localhost:8081"
    )
    
    # Topic name (manifest journey and step events only)
    MANIFEST_EVENTS_TOPIC: str = os.getenv(
        "MANIFEST_EVENTS_TOPIC",
        "skyhigh.manifest.events.v1"
    )
    
    # Consumer settings
    CONSUMER_GROUP_ID: str = os.getenv(
        "CONSUMER_GROUP_ID",
        "control-tower-consumer"
    )
    
    # Enable/disable Kafka (for fallback to logging)
    KAFKA_ENABLED: bool = os.getenv("KAFKA_ENABLED", "true").lower() == "true"


kafka_config = KafkaConfig()




