# Configuration — code-analyser-repo-ndngakzq

<!-- alpha8-narrative:overview -->
## Overview

This page documents the configuration layer across 92 environment variables, 19 command-line flags, and 4 feature flags that control runtime behavior throughout the codebase. All CLI options are managed through argparse, while feature flags are toggled via environment variables. The settings system encompasses 145 distinct fields that developers can adjust to customize execution, model selection, and operational modes.

Key environment variables include `AGENTIC_MODE_ENABLED` for autonomous operation control, `ALLOWED_MODELS` to constrain model access, and `APPROVAL_MODE` paired with `APPROVAL_TIMEOUT_HOURS` to govern human-in-the-loop workflows. Feature flags like `ENABLE_TOOL_ACTIVITY_TRACKING` and `ENABLE_PROMPT_CACHING` allow teams to toggle observability and performance optimizations without code changes, while `ENABLE_DYNAMIC_SUBSKILLS` controls skill composition at runtime.

The tables below enumerate all detected configuration points with their source locations and usage contexts. Review these entries to understand how to configure the system for your deployment environment or to trace how specific behaviors are controlled.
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

