#!/bin/bash
# Register Avro schemas in Schema Registry (manifest events only)
# Schema Registry expects: {"schema": "<Avro JSON as escaped string>"}

SCHEMA_REGISTRY_URL="${SCHEMA_REGISTRY_URL:-http://localhost:8081}"
SCHEMA_DIR="$(dirname "$0")/../schemas"
AVSC="$SCHEMA_DIR/manifest_event.avsc"

echo "Registering schemas in Schema Registry..."
[ -f "$AVSC" ] || { echo "Schema not found: $AVSC"; exit 1; }

# Build {"schema": "..."} and POST (Schema Registry expects JSON with schema as string)
python -c "import json,sys; d=open(sys.argv[1],encoding='utf-8').read(); print(json.dumps({'schema':d}))" "$AVSC" \
| curl -sS -f -X POST \
  -H "Content-Type: application/vnd.schemaregistry.v1+json" \
  --data-binary @- \
  "$SCHEMA_REGISTRY_URL/subjects/skyhigh.manifest.events.v1-value/versions" || {
  echo "Failed to register manifest_event.avsc. Is Schema Registry up? curl -s $SCHEMA_REGISTRY_URL"
  exit 1
}

echo ""
echo "Manifest event schema registered"
echo ""
echo "Schemas registered successfully!"
