# Configuration — code-analyser-repo-7wur7mhr

<!-- alpha8-narrative:overview -->
## Overview

This page catalogs the configuration interface for the system, spanning 92 environment variables, 19 CLI flags, and 4 feature flags. The substrate relies primarily on environment variables for runtime behavior and uses argparse for command-line options. Configuration controls everything from model selection and approval workflows to retrieval strategies and observability features.

Key environment variables include `AGENTIC_MODE_ENABLED` for toggling autonomous behavior, `ALLOWED_MODELS` for constraining model access, and `APPROVAL_MODE` paired with `APPROVAL_TIMEOUT_HOURS` for gating execution flow. Feature flags like `ENABLE_TOOL_ACTIVITY_TRACKING` and `ENABLE_PROMPT_CACHING` provide runtime toggles for instrumentation and performance optimization, all backed by environment variable checks. The `APPLICABLE_PHASES` variable suggests a phased execution model, while `ARC_RETRIEVAL` hints at retrieval-augmented components.

The tables below break down each configuration dimension by name, source location, and context. Use them to understand what levers exist, where they're read, and how they shape system behavior during development and deployment.
<!-- /alpha8-narrative:overview -->
What this service can be configured with — env vars (typed where a settings class declares them), feature flags, and CLI arguments.

## Pages

- [Environment](./environment.md) — **92 env vars** across **16 settings class(es)**
- [Feature flags](./feature-flags.md) — **3** flag(s)
- [CLI](./cli.md) — **19** flag(s)

## What each page is for

- **Environment** is the *typed* counterpart to `operations/environments.md`: settings-class fields with type / default / required / secret flags, joined with the env-call citations and any `.env.example` documented values.
- **Feature flags** lists every flag the codebase asks about, grouped by provider (LaunchDarkly / split.io / unleash / internal / env-gated). Each row carries every call site.
- **CLI** enumerates every command-line option and argument the service exposes, grouped by the owning command.

