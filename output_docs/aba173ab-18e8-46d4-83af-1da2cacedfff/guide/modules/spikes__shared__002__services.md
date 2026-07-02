# Module — `spikes/SHARED-002/services`

_Domain hint: `Service dependency / build configuration`_

## Responsibility

Declares Python runtime dependencies for the FastAPI-based services in the SHARED-002 spike, pinning versions of `fastapi`, `uvicorn`, `httpx`, and `pydantic` needed to run and develop the service layer. This module is isolated in the dependency graph (no internal fan-in or fan-out) and functions purely as a package manifest.

## Public surface

- `requirements.txt`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/SHARED-002/services/requirements.txt` | Specifies Python package dependencies for FastAPI services, including the FastAPI web framework,… | — |

---

See also: [Modules index](index.md) — every module in this run.
