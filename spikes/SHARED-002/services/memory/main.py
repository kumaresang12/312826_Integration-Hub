"""
Mock Memory service for local development.
"""
from fastapi import FastAPI
from pydantic import BaseModel
from typing import Dict, Any

app = FastAPI(title="Local Memory Service")

# Simple in-memory store (mock)
MEMORY_DB: Dict[str, Dict[str, Any]] = {}


class StoreRequest(BaseModel):
    tenant_id: str
    action: str
    payload: Dict[str, Any]


@app.get("/health")
async def health():
    return {"status": "ok", "service": "memory"}


@app.post("/store")
async def store_memory(request: StoreRequest):
    MEMORY_DB[request.tenant_id] = {
        "action": request.action,
        "payload": request.payload,
    }
    return {"success": True, "tenant_id": request.tenant_id}


@app.get("/get/{tenant_id}")
async def get_memory(tenant_id: str):
    return {"tenant_id": tenant_id, "data": MEMORY_DB.get(tenant_id)}
