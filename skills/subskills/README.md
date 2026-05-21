# Ask Mode Subskills

This folder contains **dynamic subskills** that the Ask Mode flow can load
on top of the base skill (always `ask_mode.md`) when the user's prompt
matches a specific domain. The subskill body is **composed inside** the
base skill — it never replaces it. The base skill's guardrails always
remain in force.

> **Architecture note.** The base skill is unified: every ask-mode turn
> loads `ask_mode.md` as the system prompt. The legacy per-source skill
> mechanism (where files like `ask_sap.md` would *replace* the base
> system prompt for SAP-resolved EM sources) is **retired** — the file
> has been deleted from `skills/` and all skill-swapping fallback paths
> (`_llm_fallback_prompt`, retry-on-low-confidence, retry-on-SCOPE_REFUSAL)
> have been removed from `journey_builder_service.py`. All domain
> specialisation now flows exclusively through subskill composition,
> regardless of the `ENABLE_PROMPT_BASED_ROUTING` setting.

## How it works at runtime

1. User sends a message in Ask Mode.
2. The base skill (`ask_mode.md`) is loaded into the system prompt as
   usual.
3. `SubskillClassifier` runs:
   - **Fast path** (no LLM call): if the message contains
     `min_trigger_matches` tokens from a single subskill's
     `triggers:` front-matter list, that subskill is loaded immediately.
   - **LLM path**: otherwise, a fast LLM (`SUMMARIZATION_MODEL` by default)
     is asked to pick one subskill from the catalog. Low confidence
     (< `confidence_threshold`) or a timeout → no subskill loaded.
4. If a subskill is chosen, its body is appended to the system prompt
   using the format defined in `composition` in `_config.json`.
5. Enterprise-memory context and chat-document context are then injected
   as usual.

## Files in this folder

| File | Purpose |
|------|---------|
| `_config.json` | All runtime knobs — threshold, timeout, model, composition format, per-base allow/deny |
| `_classifier_prompt.md` | System prompt used by the classifier LLM (placeholders: `{{CATALOG}}`, `{{THRESHOLD}}`, `{{USER_PROMPT}}`) |
| `README.md` | This file |
| `<name>.md` | Each non-underscore-prefixed file is a discoverable subskill |

Files whose name starts with `_` are infrastructure config; everything
else is treated as a subskill and auto-discovered on next request via
filesystem mtime invalidation (no server restart required).

## Adding a new subskill

1. Create a new file `skills/subskills/<your_subskill_name>.md`.
2. Start the file with YAML front-matter:

   ```yaml
   ---
   name: <your_subskill_name>
   description: <one or two sentences explaining when this subskill should be loaded>
   triggers: [<keyword1>, <keyword2>, <multi word phrase>, ...]
   ---
   ```

3. Below the front-matter, write the subskill body in plain markdown. This
   body is appended directly into the system prompt when the subskill is
   chosen. Treat it like a focused expert system prompt — domain rules,
   terminology, output style, etc.
4. (Optional) Add the subskill name to `_config.json`'s
   `per_base_skill.<base>.allow` list if you want it to be eligible for a
   specific base skill. Bases not listed in `per_base_skill` accept all
   subskills by default.
5. Save the file. The next Ask Mode request auto-discovers it (the loader
   does a fresh `mtime` scan on every call and reloads only when the
   directory has changed).

## Disabling subskills

There are three layers of off-switch (first hit wins):

| Layer | How to disable | Effect |
|-------|----------------|--------|
| **Environment** | `ENABLE_DYNAMIC_SUBSKILLS=false` in `.env` or k8s ConfigMap | Classifier is never even instantiated. Zero overhead. |
| **File** | `"enabled": false` in `_config.json` | Classifier returns `None` immediately. |
| **Per-base** | `per_base_skill.<base>.enabled = false` in `_config.json` | Classifier skips when that base is active. |

In all three cases the base skill is the only thing loaded.

## YAML front-matter format

The loader uses a tiny in-house parser (no `pyyaml` dependency) so the
front-matter must follow this exact shape:

```yaml
---
name: financial_analyzer            # required — must match the file stem
description: One or two sentences.  # required — used by the classifier LLM
triggers: [forecast, revenue, p&l]  # optional — used by the fast path
---
```

Only flat `key: value` and `key: [item1, item2]` are recognised. No nested
maps, no multi-line strings. If you need those, ask before adding them so
we can decide whether to switch to `pyyaml`.

## Out of scope (do not request without discussion)

- Loading more than one subskill at once
- Per-user or per-tenant subskill overrides
- Subskill A/B testing or analytics
