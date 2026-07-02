# Configuration — code-analyser-repo-5_vr8tho

<!-- alpha8-narrative:overview -->
## Overview

This repository exposes its configuration through 92 environment variables, 19 command-line flags parsed via argparse, and 4 feature flags backed by environment variables. The system uses a settings-driven architecture with 145 distinct configuration fields, allowing operators to tune behavior across model selection, approval workflows, caching strategies, and execution modes without modifying code.

Key environment variables include `AGENTIC_MODE_ENABLED` for toggling autonomous operation, `ALLOWED_MODELS` to constrain which language models the system can invoke, and `APPROVAL_MODE` paired with `APPROVAL_TIMEOUT_HOURS` to control human-in-the-loop gates. Feature flags like `ENABLE_PROMPT_CACHING` and `ENABLE_DYNAMIC_SUBSKILLS` gate experimental capabilities that affect performance and task decomposition logic.

The tables below enumerate all detected configuration points, grouping environment variables, CLI flags, and feature flags with their locations in the codebase. Use this reference to understand what levers are available when deploying or extending the system.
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

