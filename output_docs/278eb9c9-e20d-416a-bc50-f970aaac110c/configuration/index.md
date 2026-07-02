# Configuration — code-analyser-repo-hqyadf9e

<!-- alpha8-narrative:overview -->
## Overview

This page documents the configuration surface for the application, which exposes 92 environment variables, 19 CLI flags, and 4 feature flags. The CLI interface is built on argparse, while feature flags are controlled through environment variables. Additionally, 145 settings fields are defined across the codebase, providing fine-grained control over system behavior.

Key configuration touchpoints include `AGENTIC_MODE_ENABLED`, which toggles autonomous agent behavior, and `APPROVAL_MODE` paired with `APPROVAL_TIMEOUT_HOURS`, which govern human-in-the-loop workflows. Feature flags like `ENABLE_PROMPT_CACHING` and `ENABLE_DYNAMIC_SUBSKILLS` allow runtime control of performance optimizations and capability toggles without code changes. The `ALLOWED_MODELS` variable constrains which AI models the system can invoke.

The tables below enumerate all detected configuration points with their locations in the source. Use this reference to understand what levers are available when deploying or integrating the application, and to trace how specific behaviors are controlled at runtime.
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

