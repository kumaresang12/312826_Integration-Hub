# Module — `tests/data`

_Domain hint: `test fixtures for workflow/journey orchestration and agent matching`_

## Responsibility

Holds static JSON fixture data used by the test suite. Provides mock payloads representing workflows (collect-to-cash, proposal development, medical device launch, mainframe modernization), journey creation payloads, and agent matching test data. These fixtures support unit and integration tests for journey creation, workflow processing, prompt building, and agent selection logic. The module is isolated with no code imports.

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
| `tests/data/create_journey_payload.json` | This file serves as test data containing a JSON payload that defines a two-phase migration journe… | — |
| `tests/data/mock_c2c.json` | Provides mock test data representing a collect-to-cash workflow structured across four phases (Di… | — |
| `tests/data/mock_example_workflow.json` | This file provides mock workflow data representing a proposal development process. It defines a m… | — |
| `tests/data/mock_negative_workflow.json` | Provides mock workflow data representing a medical device development and launch process, includi… | — |
| `tests/data/mock_prompt_builder_workflow.json` | This file provides mock workflow configuration data for testing a mainframe modernization process… | — |
| `tests/data/test_payload.json` | Provides test data in JSON format for validating agent matching logic, skill definitions, and met… | — |

---

See also: [Modules index](index.md) — every module in this run.
