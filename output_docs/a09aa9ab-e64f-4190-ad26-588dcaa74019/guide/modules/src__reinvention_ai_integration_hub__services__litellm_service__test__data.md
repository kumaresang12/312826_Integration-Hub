# Module — `src/reinvention_ai_integration_hub/services/litellm_service/test/data`

_Domain hint: `Test fixtures for LLM-based transcript/conversation processing`_

## Responsibility

Provides static test fixture data (sample transcripts) used by the litellm_service test suite. Contains a Q1 planning meeting transcript (`sample_transcript.txt`) and a customer service PIN-change dialogue (`testdata1.txt`) that serve as realistic input for exercising transcript processing, summarization, or conversation analysis functionality in the LiteLLM service. This module is isolated with no code dependencies and is consumed only by test files reading these fixtures from disk.

## Public surface

- `sample_transcript.txt`
- `testdata1.txt`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/services/litellm_service/test/data/sample_transcript.txt` | This file serves as test data containing a sample meeting transcript for Q1 planning. It provides… | — |
| `src/reinvention_ai_integration_hub/services/litellm_service/test/data/testdata1.txt` | This is a test data file containing a sample customer service transcript between an ABC Bank agen… | — |

---

See also: [Modules index](index.md) — every module in this run.
