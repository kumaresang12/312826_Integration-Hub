# Multi-tenant agentic AI orchestration / integration hub — LLM chat completions, journey (workflow) planning and durable execution, MCP tool and A2A agent invocation, with ITSM and marketplace agent integrations Documentation — Security

<!-- alpha8-narrative:overview -->
## Overview

This page examines the security posture of the application's HTTP surface and configuration. The analysis identified 66 routes, all of which are currently open with no authentication or authorization middleware detected. This means every endpoint—from data retrieval to potential mutation operations—is accessible without credential checks at the route layer.

No hardcoded secrets were found in the scanned codebase, which is a positive signal for secret hygiene. However, the analysis also detected zero environment variables or configuration files referencing auth tokens, API keys, or similar sensitive values. This absence may indicate either that secrets are managed outside the scanned scope or that the application does not yet integrate with external services requiring credentials.

The tables below break down the open routes by path and handler, allowing you to assess which endpoints warrant protection. Use this data to prioritize adding authentication middleware to sensitive operations and to verify that any production secrets are indeed externalized and not inadvertently committed.
<!-- /alpha8-narrative:overview -->
Reviewer-ready snapshot of the system's auth posture, environment configuration touchpoints, and any literal credentials the static scan caught. Every row links to the page that backs it with file:line citations.

| Signal | Count | Status | Page |
|---|---|---|---|
| Routes with auth required | 0 of 66 (0%) | 🔴 mostly open | [auth-summary.md](auth-summary.md) |
| Open (unauth) routes | 66 | 🔴 attention | [route-auth-matrix.md](route-auth-matrix.md) |
| Environment variables read | 0 | 🟢 minimal | [secrets-config.md](secrets-config.md) |
| Suspected secret literals | 0 | 🟢 none | [secrets-config.md](secrets-config.md) |
| Config-file references | 0 | 🟢 minimal | [secrets-config.md](secrets-config.md) |

Bands are heuristic and intentionally cautious for security signals: **any** suspected secret literal flips the band to 🔴 because each candidate warrants a manual review, even when the match shape is low-confidence.
