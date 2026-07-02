# Module — `tests/data`

_Domain hint: `Test fixtures for workflow and journey orchestration`_

## Responsibility

Holds static JSON test fixtures used by the test suite, including sample workflows (collect-to-cash, proposal development, medical device, mainframe-to-cloud migration), journey creation payloads, and GPT-4 model configuration payloads. These files provide input data for validating workflow processing, journey creation, and prompt builder functionality without depending on other modules.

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
| `tests/data/create_journey_payload.json` | Provides test fixture data as JSON representing a journey structure with planning and execution p… | — |
| `tests/data/mock_c2c.json` | This file provides mock JSON test data representing a complete collect-to-cash workflow. It defin… | — |
| `tests/data/mock_example_workflow.json` | Provides mock JSON data representing a 9-step workflow for proposal development and submission. T… | — |
| `tests/data/mock_negative_workflow.json` | This file provides mock JSON data representing a negative test workflow for medical device develo… | — |
| `tests/data/mock_prompt_builder_workflow.json` | Provides mock test data representing a complete prompt builder workflow configuration for a mainf… | — |
| `tests/data/test_payload.json` | Provides test data payload in JSON format containing GPT-4 model configuration parameters and wor… | — |

---

See also: [Modules index](index.md) — every module in this run.
