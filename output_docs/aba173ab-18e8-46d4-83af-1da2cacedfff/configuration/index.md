# Configuration — code-analyser-repo-gord7d8b

<!-- alpha8-narrative:overview -->
## Overview

This page catalogs the configuration surface for the system, covering 92 environment variables, 19 command-line flags, and 4 feature flags. The configuration layer spans runtime behavior controls, model selection, and operational modes, all discoverable through argparse-based CLI tooling and environment-driven settings.

Key environment variables include `AGENTIC_MODE_ENABLED` for toggling autonomous operation, `ALLOWED_MODELS` for constraining model selection, and `APPROVAL_MODE` with its companion `APPROVAL_TIMEOUT_HOURS` for gating operations on human review. Feature flags like `ENABLE_PROMPT_CACHING` and `ENABLE_DYNAMIC_SUBSKILLS` control experimental capabilities at runtime without code changes. The 145 settings fields suggest a richly typed configuration schema that validates input and provides defaults across the stack.

The tables below break down each environment variable, CLI flag, and feature flag with its type, default value, and source location. Use this reference when integrating the system into new environments or debugging configuration-related issues in deployments.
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

