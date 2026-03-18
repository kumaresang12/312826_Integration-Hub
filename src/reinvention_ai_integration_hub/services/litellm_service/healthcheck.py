#!/usr/bin/env python3
import sys
import urllib.request

try:
    req = urllib.request.Request(
        "http://localhost:4000/health",
        headers={"Authorization": "Bearer sk-1234"}
    )
    urllib.request.urlopen(req, timeout=5)
    sys.exit(0)
except Exception as e:
    print(f"Healthcheck failed: {e}")
    sys.exit(1)
