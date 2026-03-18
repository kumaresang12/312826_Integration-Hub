#!/bin/sh
set -e

echo " Waiting for LiteLLM server to be ready..."

# Wait for LiteLLM to be healthy (max 60 seconds)
for i in $(seq 1 60); do
  if curl -s -f -H "Authorization: Bearer ${LITELLM_API_KEY}" http://litellm:4000/health > /dev/null 2>&1 || \
     curl -s -H "Authorization: Bearer ${LITELLM_API_KEY}" http://litellm:4000/v1/models > /dev/null 2>&1; then
    echo " LiteLLM server is ready!"
    break
  fi
  echo "   Attempt $i/60 - waiting..."
  sleep 2
done

echo "🔄 Running MCP config sync..."
cd /app
python3 sync_config_to_db.py

echo " Sync complete! Container will exit."
