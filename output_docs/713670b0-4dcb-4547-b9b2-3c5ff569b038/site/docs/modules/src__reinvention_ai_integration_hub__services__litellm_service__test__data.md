# Module — `src/reinvention_ai_integration_hub/services/litellm_service/test/data`

_Domain hint: `AI/LLM integration test fixtures (meeting and call transcripts)`_

## Responsibility

Provides static test fixture data (sample transcripts) used by the LiteLLM service's test suite. Contains realistic textual inputs — a Q1 planning meeting transcript and a banking customer service call transcript — that back tests exercising transcript-processing behavior. This directory is isolated in the dependency graph and is consumed only via file reads by neighboring test code in the `litellm_service` test package.

## Public surface

- `sample_transcript.txt`
- `testdata1.txt`

## Collaborators

- `reinvention_ai_integration_hub.services.litellm_service.test`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/services/litellm_service/test/data/sample_transcript.txt` | Provides sample meeting transcript data for testing the LiteLLM service. Contains a realistic Q1… | — |
| `src/reinvention_ai_integration_hub/services/litellm_service/test/data/testdata1.txt` | Test data file containing a customer service call transcript between a banking agent and customer… | — |

---

See also: [Modules index](index.md) — every module in this run.
