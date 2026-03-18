#!/bin/bash
# Create Kafka topics for manifest events only
# Uses docker exec kafka-broker when that container is running; otherwise kafka-topics / kafka-topics.sh from PATH.

KAFKA_BROKER="${KAFKA_BROKER:-localhost:9092}"

echo "Creating Kafka topics..."

run_create() {
  if docker ps -q -f name=^kafka-broker$ 2>/dev/null | grep -q .; then
    # MSYS_NO_PATHCONV=1 stops Git Bash from rewriting /usr/bin/... to C:/Program Files/Git/usr/bin/...
    MSYS_NO_PATHCONV=1 docker exec kafka-broker /usr/bin/kafka-topics --create \
      --bootstrap-server localhost:9092 \
      --topic skyhigh.manifest.events.v1 \
      --partitions 3 \
      --replication-factor 1 \
      --config cleanup.policy=delete \
      --config retention.ms=604800000 \
      --if-not-exists
  elif command -v kafka-topics.sh >/dev/null 2>&1; then
    kafka-topics.sh --create \
      --bootstrap-server "$KAFKA_BROKER" \
      --topic skyhigh.manifest.events.v1 \
      --partitions 3 \
      --replication-factor 1 \
      --config cleanup.policy=delete \
      --config retention.ms=604800000 \
      --if-not-exists
  elif command -v kafka-topics >/dev/null 2>&1; then
    kafka-topics --create \
      --bootstrap-server "$KAFKA_BROKER" \
      --topic skyhigh.manifest.events.v1 \
      --partitions 3 \
      --replication-factor 1 \
      --config cleanup.policy=delete \
      --config retention.ms=604800000 \
      --if-not-exists
  else
    echo "kafka-topics not found and kafka-broker container not running."
    echo "Start Kafka with: docker-compose -f docker-compose-kafka.yaml up -d"
    echo "Or install Kafka and add kafka-topics / kafka-topics.sh to PATH."
    exit 1
  fi
}

run_list() {
  if docker ps -q -f name=^kafka-broker$ 2>/dev/null | grep -q .; then
    MSYS_NO_PATHCONV=1 docker exec kafka-broker /usr/bin/kafka-topics --list --bootstrap-server localhost:9092
  elif command -v kafka-topics.sh >/dev/null 2>&1; then
    kafka-topics.sh --list --bootstrap-server "$KAFKA_BROKER"
  elif command -v kafka-topics >/dev/null 2>&1; then
    kafka-topics --list --bootstrap-server "$KAFKA_BROKER"
  else
    exit 1
  fi
}

run_create

echo "Topics created successfully!"
echo ""
echo "List topics:"
run_list
