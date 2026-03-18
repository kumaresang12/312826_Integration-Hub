import pytest
import httpx

BASE_URL = "http://localhost:8002"

@pytest.mark.asyncio
async def test_chat_completions_stream():
    """
    Test the /v1/chat/completions/stream endpoint for streaming chat responses.
    """
    url = f"{BASE_URL}/v1/chat/completions/stream"
    headers = {
        "tenant-id": "ihtenant1",
        "accept": "text/event-stream"
    }
    payload = {
        "model": "bedrock-claude-3-5-sonnet",
        "messages": [
            {"role": "user", "content": "Hello, world!"}
        ],
        "stream": True
    }
    async with httpx.AsyncClient(timeout=10.0) as client:
        async with client.stream("POST", url, headers=headers, json=payload) as response:
            assert response.status_code == 200
            # Read a few events from the stream
            chunk_count = 0
            async for line in response.aiter_lines():
                if line.strip():
                    chunk_count += 1
                if chunk_count >= 2:
                    break
            assert chunk_count >= 1, "No stream data received from API"
