import pytest
import httpx

BASE_URL = "http://localhost:8002"

@pytest.mark.asyncio
async def test_chat_completions_query():
    """
    Test the /v1/chat/completions endpoint for a standard (non-streaming) chat completion response.
    """
    url = f"{BASE_URL}/v1/chat/completions"
    headers = {
        "tenant-id": "ihtenant1",
        "accept": "application/json"
    }
    payload = {
        "model": "bedrock-claude-3-5-sonnet",
        "messages": [
            {"role": "user", "content": "What is the capital of France?"}
        ]
    }
    async with httpx.AsyncClient(timeout=10.0) as client:
        response = await client.post(url, headers=headers, json=payload)
        assert response.status_code == 200
        data = response.json()
        assert "choices" in data
        assert isinstance(data["choices"], list)
        assert any("Paris" in choice.get("message", {}).get("content", "") for choice in data["choices"])
