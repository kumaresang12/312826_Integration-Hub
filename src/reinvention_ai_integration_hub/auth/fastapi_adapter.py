"""Backward-compatible alias to shared auth shim FastAPI adapter module."""

import sys

from Common_Utility.reinvention_ai_auth_shim import fastapi_adapter as _shared_fastapi_adapter

sys.modules[__name__] = _shared_fastapi_adapter
