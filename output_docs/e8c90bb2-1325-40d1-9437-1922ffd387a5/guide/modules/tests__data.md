# Module — `tests/data`

_Domain hint: `Test fixtures for workflow/journey automation and agent-matching systems`_

## Responsibility

Holds static JSON test fixtures used by the test suite to simulate workflows, journeys, and API payloads across diverse domains (mainframe migration, collect-to-cash, proposal development, medical device development, agent matching). These fixtures provide realistic multi-phase, multi-step workflow data — including agent assignments, model specifications, and skill mappings — for exercising journey creation, prompt building, workflow processing, and agent-matching logic. The module is isolated in the dependency graph (no imports in or out), serving purely as test data consumed at runtime by test files via file I/O.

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

See also: [Modules index](index.md) — every module in this run.
