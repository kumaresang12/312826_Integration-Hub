# Configuration — code-analyser-repo-bkaeruvu

<!-- alpha8-narrative:overview -->
## Overview

This page inventories the configuration surface across 92 environment variables, 19 CLI flags, and 4 feature flags that control runtime behavior. The system relies on environment variables as its primary configuration mechanism, with `argparse` providing command-line overrides and a settings layer consolidating 145 typed fields for validation and defaults.

Key environment variables like `AGENTIC_MODE_ENABLED`, `ALLOWED_MODELS`, and `APPROVAL_MODE` govern core operational modes, while feature flags such as `ENABLE_TOOL_ACTIVITY_TRACKING` and `ENABLE_PROMPT_CACHING` toggle specific behaviors without code changes. The `APPROVAL_TIMEOUT_HOURS` variable exemplifies domain-specific controls that tune workflow characteristics, and `APPLICABLE_PHASES` demonstrates the system's phase-based execution model.

The tables below detail each configuration point with its type, default value, and source location. Use this reference to understand what levers are available when deploying or integrating the system, and consult the settings field catalog to see how raw configuration inputs map to validated runtime state.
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

