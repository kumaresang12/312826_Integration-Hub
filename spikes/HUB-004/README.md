# HUB-004: Kafka Event Backbone Integration

## Story

As a Hub engineer, I want to validate that Kafka can serve as our event backbone with proper correlation, so that we can build observability on top of it.

## Questions to Answer

- Can we emit events from Hub and Temporal with consistent correlation IDs?
- Can we achieve low-latency event delivery suitable for real-time observability?
- Can Schema Registry enforce event contract compatibility?

## Experiment

Deploy Kafka + Schema Registry. Emit journey and step events from Hub and Temporal. Consume in mock Control Tower. Verify correlation IDs flow through.

## Acceptance Criteria

✅ **Events flow Hub → Kafka → Consumer with low latency**  
✅ **All events contain tenant_id, journey_id, workflow_run_id, trace_id**  
✅ **Schema Registry validates event schemas**  
✅ **Topic design documented**

## Quick Start

### Prerequisites

- Docker & Docker Compose
- Python 3.11+
- `kafka` folder must be sibling to `temporal-experiment` folder

### Step 1: Start Kafka & Schema Registry

```bash
cd spikes/kafka
docker-compose -f docker-compose-kafka.yaml up -d
```

Wait ~30 seconds for services to start.

**Ports:**
- Kafka: `localhost:9092`
- Schema Registry: `http://localhost:8081`
- Schema Registry UI: `http://localhost:8085`
- Kafka UI: `http://localhost:8089`

### Step 2: Create Kafka Topics

```bash
cd spikes/kafka
bash scripts/create_topics.sh
```

### Step 3: Register Avro Schemas

```bash
cd spikes/kafka
bash scripts/register_schemas.sh
```

**Verify:**
```bash
curl -s http://localhost:8081/subjects
# Should include: skyhigh.manifest.events.v1-value
```

### Step 4: Install Dependencies

```bash
cd spikes/kafka
pip install -r requirements.txt
```

### Step 5: Start Control Tower Consumer

```bash
# In a new terminal
cd spikes/kafka
python consumer/control_tower_consumer.py
```

Consumer subscribes only to `skyhigh.manifest.events.v1` (manifest journey and step events).

### Step 6: Run Integration Test with Temporal

See `spikes/temporal-experiment/README.md` for Temporal setup, then:

```bash
# Start Temporal worker (in new terminal)
cd spikes/temporal-experiment/backend
python -m app.services.temporal_worker default skyhigh-tasks-default

# Run workflow test (in another terminal)
cd spikes/temporal-experiment/tests
python test_plan_execution.py
```

## Verify Acceptance Criteria

### 1. Events Flow with Low Latency

**Test:** Events should be delivered within seconds.

**Expected Output:**
- Consumer receives events within 1-5 seconds of emission
- Worker logs show events being emitted
- Consumer logs show events being received

**Verify:**
```powershell
# Check consumer logs - should see events arriving quickly after workflow execution
# Check worker logs - should show "Event emitted to Kafka"
```

### 2. All Events Contain Correlation IDs

**Test:** Verify all events include required correlation IDs.

**Expected:** Every event contains:
- `tenant_id` - Tenant identifier
- `journey_id` - Journey/plan identifier
- `workflow_run_id` - Temporal workflow execution ID
- `trace_id` - Distributed trace identifier

**Verify:**
```bash
# Check consumer logs - each event should show:
# "tenant_id=default | journey_id=... | workflow_run_id=... | trace_id=..."
```

### 3. Schema Registry Validates Event Schemas

**Test:** Schema Registry enforces schema compatibility.

**Expected:**
- Schemas registered in Schema Registry
- Events validated against schemas
- Invalid events rejected

**Verify:**
```powershell
# List registered schemas
curl.exe http://localhost:8081/subjects

# View schema details
curl.exe http://localhost:8081/subjects/skyhigh.journey.events.v1-value/versions/1
curl.exe http://localhost:8081/subjects/skyhigh.step.events.v1-value/versions/1
```

### 4. Topic Design Documented

**Documentation:** See `TOPIC_DESIGN.md` for complete topic design.

**Topics:**
- `skyhigh.journey.events.v1` - Journey-level events (started, completed, failed)
- `skyhigh.step.events.v1` - Step-level events (started, completed, failed)

## Event Flow

```
Temporal Workflow → Event Emitter → Kafka Producer → Kafka Topics
                                                          ↓
                                              Kafka Consumer → Control Tower
```

### Event Types

**Journey Events:**
- `journey.started` - Journey execution begins
- `journey.completed` - Journey execution completes successfully
- `journey.failed` - Journey execution fails

**Step Events:**
- `step.started` - Individual step execution begins
- `step.completed` - Individual step execution completes
- `step.failed` - Individual step execution fails

### Correlation IDs

All events include correlation IDs for observability:
```json
{
  "correlation_ids": {
    "tenant_id": "default",
    "journey_id": "journey-abc123",
    "workflow_run_id": "plan-default-session-xyz-12345",
    "trace_id": "trace-xyz789"
  }
}
```

## Architecture

### Components

1. **Kafka Producer** (`producer/kafka_producer.py`)
   - Serializes events using Avro
   - Publishes to Kafka topics
   - Handles schema registration

2. **Kafka Consumer** (`consumer/control_tower_consumer.py`)
   - Consumes from Kafka topics
   - Deserializes Avro events
   - Validates correlation IDs
   - Logs events for observability

3. **Schema Registry**
   - Stores Avro schemas
   - Validates event compatibility
   - Enables schema evolution

### Integration with Temporal

Events are emitted from Temporal workflows via:
- `temporal-experiment/backend/app/services/event_emitter.py` - Event emission service
- Automatically finds `kafka` directory and uses Kafka producer
- Events include workflow correlation IDs

## Troubleshooting

**Kafka not found:**
- Ensure `kafka` folder is sibling to `temporal-experiment`
- Check path resolution in worker/event_emitter logs

**Schema Registry errors:**
- Verify Schema Registry is running: `curl -s http://localhost:8081/subjects`
- Re-register schemas: `bash scripts/register_schemas.sh`

**No events consumed:**
- Verify topics exist: `docker exec kafka-broker /usr/bin/kafka-topics --list --bootstrap-server localhost:9092`
- Check consumer group: `docker exec kafka-broker /usr/bin/kafka-consumer-groups --bootstrap-server localhost:9092 --list`
- Verify consumer is running and connected

**Schema registration fails:**
- Use bash script: `bash scripts/register_schemas.sh`
- Verify Schema Registry is accessible: `curl -s http://localhost:8081/subjects`

**Events not appearing:**
- Check worker logs for "Kafka producer loaded successfully"
- Verify Kafka broker is running: `docker ps | grep kafka`
- Check consumer logs for connection errors

## Related Documentation

- `TOPIC_DESIGN.md` - Detailed topic design and configuration
- `schemas/manifest_event.avsc` - Manifest event Avro schema (journey and step events)
- `spikes/temporal-experiment/README.md` - Temporal workflow setup

## Integration with HUB-001 (Temporal)

This POC integrates with Temporal workflows (HUB-001) to emit events. The workflow:
1. Executes plan steps in Temporal
2. Emits events to Kafka via EventEmitter
3. Events flow through Kafka to Control Tower consumer
4. All events include correlation IDs for observability

See `spikes/temporal-experiment/README.md` for complete Temporal setup.