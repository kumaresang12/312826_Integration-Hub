"""Backward-compatible alias to shared auth shim keycloak module."""

import sys

from Common_Utility.reinvention_ai_auth_shim import keycloak as _shared_keycloak

sys.modules[__name__] = _shared_keycloak
