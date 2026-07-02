# Module — `tests/data` (LLD)

The `tests/data` directory functions as a leaf module with zero fan-in and zero fan-out, holding six static JSON fixtures that test code consumes at runtime without any programmatic exports or collaborators. Its responsibility is to provide representative payloads for workflow orchestration scenarios—`mock_example_workflow.json` simulates a nine-step proposal development process, `mock_c2c.json` covers collect-to-cash phases, `mock_prompt_builder_workflow.json` encodes a mainframe modernization configuration, and `mock_negative_workflow.json` exercises an eight-step medical-device protocol. Because this module has no dependent or dependency modules in the graph, it remains entirely isolated; test files reach into it via file-system reads rather than import statements, keeping the side-effect surface minimal and the coupling to test harnesses implicit.

The public surface enumerates all six JSON assets—`create_journey_payload.json`, `test_payload.json`, and the four mock workflow files—each serving as a fixture for a distinct domain scenario, from journey creation to hybrid LLM agent matching. No degraded files appear in the sample, indicating that the fixtures are well-formed and purpose-documented. The absence of collaborators confirms that `tests/data` is a pure data store with no outbound references to application logic or test utilities, which simplifies version control for test cases but also means any schema evolution must be synchronized manually across the consuming test suite.

For the complete file inventory and per-file purpose statements, consult the Codebase Guide entry for `tests/data`, which enumerates all six JSON documents and their respective test coverage intentions.

_Domain hint: `Test fixtures for workflow orchestration and agent-matching`_

## Responsibility

Holds static JSON fixtures used by the test suite to simulate various workflow and agent-matching scenarios, including journey creation payloads, collect-to-cash phases, proposal development workflows, negative/medical-device workflows, mainframe modernization prompt-builder configs, and hybrid LLM agent matching results. The module is isolated in the dependency graph and serves purely as test data assets consumed by test files at runtime.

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
| `tests/data/create_journey_payload.json` | Contains test data representing a journey configuration payload with two steps (assessment and mi… | — |
| `tests/data/mock_c2c.json` | Provides mock test data for a collect-to-cash (C2C) workflow, containing structured information a… | — |
| `tests/data/mock_example_workflow.json` | Provides mock JSON data representing a nine-step proposal development workflow, used for testing… | — |
| `tests/data/mock_negative_workflow.json` | Provides test data for a negative workflow scenario, defining an 8-step medical device product la… | — |
| `tests/data/mock_prompt_builder_workflow.json` | This file defines a complete mainframe modernization workflow configuration with six sequential s… | — |
| `tests/data/test_payload.json` | Contains test data in JSON format demonstrating a hybrid LLM agent-to-agent matching strategy wit… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/tests__data.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
