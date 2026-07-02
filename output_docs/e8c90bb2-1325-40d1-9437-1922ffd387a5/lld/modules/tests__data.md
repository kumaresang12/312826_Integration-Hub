# Module — `tests/data` (LLD)

The `tests/data` directory is a zero-dependency test fixture repository with no fan-in or fan-out, holding six JSON files that represent complete workflow and journey payloads across domains ranging from mainframe-to-cloud migration (`mock_prompt_builder_workflow.json`) to collect-to-cash (`mock_c2c.json`) and medical device development (`mock_negative_workflow.json`). Each fixture models multi-phase, multi-step workflows with agent assignments, skill mappings, and model specifications, providing the test suite with realistic data to validate journey creation, prompt assembly, and agent-matching logic without invoking external APIs or databases. Because the module exports only static JSON—no Python symbols—its public surface consists entirely of the six file names, consumed by test code via file I/O rather than import statements.

This isolation is intentional: `tests/data` is a pure leaf module that neither imports from nor is imported by any other module in the codebase, decoupling test data from the production dependency graph. The fixtures span diverse use cases (`create_journey_payload.json` for journey creation, `test_payload.json` for GPT-4 agent matching), ensuring coverage of both positive and negative scenarios. The lack of collaborators means changes to these files affect only the tests that read them directly, not the modules under test.

For a complete listing of the six JSON fixtures and their individual purposes, see the Codebase Guide entry for `tests/data`.

_Domain hint: `Test fixtures for workflow/journey automation and agent-matching systems`_

## Responsibility

Holds static JSON test fixtures used by the test suite to simulate workflows, journeys, and API payloads across diverse domains (mainframe migration, collect-to-cash, proposal development, medical device development, agent matching). These fixtures provide realistic multi-phase, multi-step workflow data — including agent assignments, model specifications, and skill mappings — for exercising journey creation, prompt building, workflow processing, and agent-matching logic. The module is isolated in the dependency graph (no imports in or out), serving purely as test data consumed at runtime by test files via file I/O.

## At a glance

| Dimension | Value |
|---|---|
| Files | 6 |
| Public surface | 6 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `create_journey_payload.json`
- `mock_c2c.json`
- `mock_example_workflow.json`
- `mock_negative_workflow.json`
- `mock_prompt_builder_workflow.json`
- `test_payload.json`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `tests/data/create_journey_payload.json` | This file contains test fixture data representing a journey/workflow structure with multiple phas… | — |
| `tests/data/mock_c2c.json` | Provides mock collect-to-cash workflow test data containing 12 steps organized across 4 phases (D… | — |
| `tests/data/mock_example_workflow.json` | Provides a mock JSON dataset representing a complete proposal development workflow. Contains 9 se… | — |
| `tests/data/mock_negative_workflow.json` | Provides a mock JSON dataset representing a medical device development workflow with 8 sequential… | — |
| `tests/data/mock_prompt_builder_workflow.json` | Defines a mock workflow configuration for mainframe migration to cloud. Contains 6 sequential ste… | — |
| `tests/data/test_payload.json` | Provides test data for GPT-4 API requests involving agent matching in a medical device workflow.… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/tests__data.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
