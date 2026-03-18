#!/usr/bin/env python3
"""Test if executor can detect matching payloads"""

import sys

sys.path.insert(0, "src")

import json

from reinvention_ai_integration_hub.models.chat_completion import ChatCompletionRequest, ChatMessage

# Test payload detection
request = ChatCompletionRequest(
    model="gpt-5-mini",
    messages=[
        ChatMessage(role="user", content="Execute workflow"),
        ChatMessage(
            role="assistant",
            content='{"matches": [{"agent_id": "test", "confidence": 0.95}], "strategy": "sequential"}',
        ),
    ],
)


# Test the detection logic manually
def extract_matching_payload(messages):
    for msg in messages:
        content = msg.content or ""
        try:
            content_stripped = content.strip()
            if content_stripped.startswith("{"):
                payload = json.loads(content_stripped)
                if "matches" in payload and "strategy" in payload:
                    print(f"✅ Found payload: {json.dumps(payload, indent=2)}")
                    return payload
        except json.JSONDecodeError:
            pass
    return None


payload = extract_matching_payload(request.messages)
print(f"\n📊 Detection result: {'SUCCESS' if payload else 'NO PAYLOAD FOUND'}")

# Also test the actual JourneyBuilderService
from reinvention_ai_integration_hub.services.journey_builder_service import JourneyBuilderService

service = JourneyBuilderService()
is_execution = service._detect_execution_intent(request)
print(f"🔍 Service detection: {is_execution}")
