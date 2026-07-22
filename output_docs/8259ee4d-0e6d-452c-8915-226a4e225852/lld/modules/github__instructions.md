# Module — `.github/instructions` (LLD)

The `.github/instructions` module is a zero-dependency, zero-fan-in leaf directory that holds non-executable guidance artifacts for human contributors and AI coding assistants. Its sole public surface is `coding.instructions.md`, which establishes behavioral constraints — discouraging unsolicited documentation creation and requiring explicit requirements before any change — rather than exposing types, functions, or classes. With a fan-out of zero and no collaborators, this module sits entirely outside the runtime dependency graph; it influences development workflow without participating in compilation or test execution.

Because no other module imports from `.github/instructions`, it carries no coupling risk and imposes no layering constraints on the rest of the system. The absence of degraded files and the single-file inventory make this one of the simplest modules to audit: the responsibility is purely pedagogical, and the surface area is minimal. Engineers onboarding to the project should treat this module as a meta-artifact that shapes how changes are proposed and reviewed, not as a component that delivers functionality at runtime.

For a complete file listing and detailed breakdown of `coding.instructions.md`, consult the **Codebase Guide** entry for `.github/instructions`.

_Domain hint: `developer tooling / contributor guidelines`_

## Responsibility

Holds project-level coding instruction files (e.g., `coding.instructions.md`) that guide contributor and AI-assistant behavior, such as discouraging unsolicited documentation creation and requiring changes to be driven by explicit requirements. This module is isolated in the dependency graph and functions purely as human/AI-facing guidance rather than executable code.

## At a glance

| Dimension | Value |
|---|---|
| Files | 1 |
| Public surface | 1 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `coding.instructions.md`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `.github/instructions/coding.instructions.md` | This instructions file directs developers to avoid creating documentation files and to implement… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/github__instructions.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
