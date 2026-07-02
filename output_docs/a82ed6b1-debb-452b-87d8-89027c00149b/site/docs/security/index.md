# Multi-tenant AI agent orchestration and workflow (journey) automation platform — LLM chat completions, agentic tool use via MCP, agent-to-agent delegation, and durable human-in-the-loop workflow execution Documentation — Security

<!-- alpha8-narrative:overview -->
## Overview

This page examines the security posture across the application's 66 HTTP routes and configuration surface. The analysis found no authentication protection applied to any route, meaning all endpoints are currently open to unauthenticated access. This represents a significant exposure if any of these routes handle sensitive data or operations.

The scan detected no hardcoded secret literals in the codebase, which is a positive finding. However, the absence of environment variable references and configuration files in the analysis suggests that secrets management may be handled outside the scanned paths, or that the application does not yet implement a centralized configuration strategy. Without explicit auth middleware or route guards in place, the entire API surface is publicly accessible.

Review the route table below to identify which endpoints require authentication. Consider whether business logic currently enforces access control at a different layer, or whether protection needs to be added at the routing level.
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
