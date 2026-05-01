"""
Startup script for Journey Builder API

When EXECUTOR_BACKEND=temporal, Temporal must already be running before
starting this server.  Start it manually in a separate terminal:

    cd src/reinvention_ai_integration_hub/services/temporal_service
    podman-compose up -d

To stop Temporal:
    podman-compose down
"""

import os
import socket
import sys
from pathlib import Path

# Add src to path
src_path = Path(__file__).parent / "src"
sys.path.insert(0, str(src_path))

# Load environment variables — override=True ensures .env always wins
# over stale values that may be exported in the shell environment.
from dotenv import load_dotenv

load_dotenv(override=True)

# ---------------------------------------------------------------------------
# Temporal reachability check (warn-only — we no longer manage the lifecycle)
# ---------------------------------------------------------------------------

def _temporal_address() -> tuple[str, int]:
    raw = os.getenv("EXECUTOR_TEMPORAL_ADDRESS", "localhost:7233")
    host, _, port_str = raw.partition(":")
    return host, int(port_str or 7233)


def _is_temporal_reachable(host: str, port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(1)
        return s.connect_ex((host, port)) == 0


def check_temporal() -> None:
    """Warn if EXECUTOR_BACKEND=temporal but the server is not reachable."""
    if os.getenv("EXECUTOR_BACKEND", "local").lower() != "temporal":
        return
    host, port = _temporal_address()
    if _is_temporal_reachable(host, port):
        print(f"[temporal] Running at {host}:{port} ✓")
    else:
        compose_file = (
            src_path
            / "reinvention_ai_integration_hub"
            / "services"
            / "temporal_service"
            / "docker-compose.yml"
        )
        print(
            f"[temporal] WARNING: not reachable at {host}:{port}.\n"
            f"[temporal] Start it first:\n"
            f"[temporal]   podman-compose -f {compose_file} up -d"
        )



# ---------------------------------------------------------------------------
# Import app (after path is configured + env loaded)
# ---------------------------------------------------------------------------
from reinvention_ai_integration_hub.app import app

if __name__ == "__main__":
    import uvicorn

    # Warn if Temporal is not reachable (does not block startup)
    check_temporal()

    host = os.getenv("APP_HOST", "0.0.0.0")
    port = int(os.getenv("APP_PORT", "8002"))

    print("=" * 70)
    print("Journey Builder API - Production Setup")
    print("=" * 70)
    print(f"Starting server on http://{host}:{port}")
    print(f"API Documentation: http://{host}:{port}/docs")
    print(f"Health Check: http://{host}:{port}/health")
    print("=" * 70)

    reload = os.getenv("APP_RELOAD", "true").lower() == "true"

    uvicorn.run(
        "reinvention_ai_integration_hub.app:app" if reload else app,
        host=host,
        port=port,
        log_level=os.getenv("LOG_LEVEL", "info").lower(),
        reload=reload,
        reload_dirs=[str(src_path)] if reload else None,
    )
