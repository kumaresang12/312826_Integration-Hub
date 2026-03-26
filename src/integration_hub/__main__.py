"""CLI entrypoint: run Integration Hub via uvicorn (``integration-hub`` console script)."""

from __future__ import annotations

from os import getenv

import uvicorn
from dotenv import load_dotenv

_DEFAULT_HOST = "127.0.0.1"
_DEFAULT_PORT = 8787
_MIN_TCP_PORT = 1
_MAX_TCP_PORT = 65535
_ENV_HOST = "INTEGRATION_HUB_HOST"
_ENV_PORT = "INTEGRATION_HUB_PORT"
_UVICORN_APP = "integration_hub.v2.api.app:app"


def _parse_port(raw: str | None) -> int:
    """Parse port from environment, falling back to default on invalid values."""
    if raw is None:
        return _DEFAULT_PORT
    try:
        value = int(raw)
    except ValueError:
        return _DEFAULT_PORT
    return value if _MIN_TCP_PORT <= value <= _MAX_TCP_PORT else _DEFAULT_PORT


def main() -> None:
    """Run the Integration Hub server.

    Reads ``INTEGRATION_HUB_HOST`` and ``INTEGRATION_HUB_PORT``, falling back to
    ``127.0.0.1:8787``.
    """
    load_dotenv(override=True)
    host = getenv(_ENV_HOST, _DEFAULT_HOST)
    port = _parse_port(getenv(_ENV_PORT))
    uvicorn.run(_UVICORN_APP, host=host, port=port)


if __name__ == "__main__":
    main()
