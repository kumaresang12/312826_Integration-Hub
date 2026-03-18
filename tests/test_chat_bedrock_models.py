import pytest
import httpx

BASE_URL = "http://localhost:8002"

@pytest.mark.asyncio
@pytest.mark.parametrize("model", [
    "bedrock-claude-3-5-sonnet",
    "bedrock-claude-3-haiku"
])
async def test_chat_completions_supported_models(model):
    """
    Test /v1/chat/completions with supported Bedrock Claude models.
    """
    url = f"{BASE_URL}/v1/chat/completions"
    headers = {
        "tenant-id": "ihtenant1",
        "accept": "application/json"
    }
    payload = {
        "model": model,
        "messages": [
            {"role": "user", "content": "Say hello!"}
        ]
    }
    async with httpx.AsyncClient(timeout=15.0) as client:
        response = await client.post(url, headers=headers, json=payload)
        assert response.status_code == 200, f"Failed for model: {model}"
        data = response.json()
        assert "choices" in data
        assert isinstance(data["choices"], list)
        assert any("hello" in choice.get("message", {}).get("content", "").lower() for choice in data["choices"])
