"""Backward-compatible alias to shared auth shim dependency module."""

import sys

from Common_Utility.reinvention_ai_auth_shim import dependency as _shared_dependency

sys.modules[__name__] = _shared_dependency
