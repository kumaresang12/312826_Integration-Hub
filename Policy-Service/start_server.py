"""Launch the Common Policy Engine.

Usage:
    python start_server.py
"""
from __future__ import annotations

import uvicorn

from server.config import settings

if __name__ == "__main__":
    uvicorn.run(
        "server.main:app",
        host=settings.host,
        port=settings.port,
        log_level=settings.log_level.lower(),
        reload=False,
    )
