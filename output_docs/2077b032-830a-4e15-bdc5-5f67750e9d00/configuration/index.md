# Configuration — code-analyser-repo-qvjuh6q1

<!-- alpha8-narrative:overview -->
## Overview

This page documents the configuration surface of the system, including 92 environment variables, 19 command-line flags, and 5 feature flags. All CLI options are implemented through argparse, and feature flags are controlled via environment variables. The configuration layer also exposes 145 distinct settings fields that wire together runtime behavior across the codebase.

Several environment variables control core system modes and capabilities. `AGENTIC_MODE_ENABLED` governs whether autonomous agent behavior is active, while `APPROVAL_MODE` and `APPROVAL_TIMEOUT_HOURS` manage human-in-the-loop workflows. Model selection is constrained through `ALLOWED_MODELS`, and retrieval augmentation is toggled with `ARC_RETRIEVAL`. Feature flags like `ENABLE_PROMPT_CACHING` and `ENABLE_TOOL_ACTIVITY_TRACKING` provide fine-grained control over performance optimizations and observability features.

The tables below enumerate all detected configuration points with their source locations and usage contexts. Cross-reference these entries when troubleshooting environment-specific behavior or planning deployment configurations.
<!-- /alpha8-narrative:overview -->
What this service can be configured with — env vars (typed where a settings class declares them), feature flags, and CLI arguments.

## Pages

- [Environment](./environment.md) — **92 env vars** across **16 settings class(es)**
- [Feature flags](./feature-flags.md) — **4** flag(s)
- [CLI](./cli.md) — **19** flag(s)

## What each page is for

- **Environment** is the *typed* counterpart to `operations/environments.md`: settings-class fields with type / default / required / secret flags, joined with the env-call citations and any `.env.example` documented values.
- **Feature flags** lists every flag the codebase asks about, grouped by provider (LaunchDarkly / split.io / unleash / internal / env-gated). Each row carries every call site.
- **CLI** enumerates every command-line option and argument the service exposes, grouped by the owning command.

