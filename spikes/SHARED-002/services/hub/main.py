"""
Mock Hub service for local development.
"""
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import httpx
import os

app = FastAPI(title="Local Hub Service")

MEMORY_URL = os.getenv("MEMORY_URL", "http://memory:8081")


class JourneyRequest(BaseModel):
    tenant_id: str
    action: str
    payload: dict


@app.get("/health")
async def health():
    return {"status": "ok", "service": "hub"}


@app.post("/journey")
async def run_journey(request: JourneyRequest):
    """
    Sample end-to-end journey:
    Hub -> Memory -> Response
    """
    try:
        async with httpx.AsyncClient(timeout=5) as client:
            response = await client.post(
                f"{MEMORY_URL}/store",
                json={
                    "tenant_id": request.tenant_id,
                    "action": request.action,
                    "payload": request.payload,
                },
            )
            response.raise_for_status()
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Memory call failed: {exc}")

    return {
        "success": True,
        "tenant_id": request.tenant_id,
        "stored": True,
        "message": "Journey completed",
    }
