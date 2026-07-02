# Module — `tests/data`

_Domain hint: `Test fixtures for workflow orchestration and agent-matching`_

## Responsibility

Holds static JSON fixtures used by the test suite to simulate various workflow and agent-matching scenarios, including journey creation payloads, collect-to-cash phases, proposal development workflows, negative/medical-device workflows, mainframe modernization prompt-builder configs, and hybrid LLM agent matching results. The module is isolated in the dependency graph and serves purely as test data assets consumed by test files at runtime.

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
| `tests/data/create_journey_payload.json` | Contains test data representing a journey configuration payload with two steps (assessment and mi… | — |
| `tests/data/mock_c2c.json` | Provides mock test data for a collect-to-cash (C2C) workflow, containing structured information a… | — |
| `tests/data/mock_example_workflow.json` | Provides mock JSON data representing a nine-step proposal development workflow, used for testing… | — |
| `tests/data/mock_negative_workflow.json` | Provides test data for a negative workflow scenario, defining an 8-step medical device product la… | — |
| `tests/data/mock_prompt_builder_workflow.json` | This file defines a complete mainframe modernization workflow configuration with six sequential s… | — |
| `tests/data/test_payload.json` | Contains test data in JSON format demonstrating a hybrid LLM agent-to-agent matching strategy wit… | — |

---

See also: [Modules index](index.md) — every module in this run.
