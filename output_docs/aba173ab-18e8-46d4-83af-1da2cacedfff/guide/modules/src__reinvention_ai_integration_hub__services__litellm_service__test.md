# Module — `src/reinvention_ai_integration_hub/services/litellm_service/test`

_Domain hint: `LLM integration testing / observability for a multi-tenant AI gateway`_

## Responsibility

Provides a suite of manual/integration test scripts for the LiteLLM service, exercising its client against real proxy and SDK endpoints. Tests cover SDK-vs-proxy performance comparison, multi-model routing across providers (AWS Bedrock, Groq), transcript summarization (streaming and batch), multi-tenant model access restrictions, and rate-limit/throttling enforcement. Each script loads configuration from environment (via `dotenv` and the sibling `config` module) and drives `LiteLLMClient` from the parent `litellm_service` package, emitting JSON reports of metrics like latency, token usage, and success rates.

## Public surface

- `PerformanceComparison`
- `MultiModelProxyTester`
- `TranscriptSummarizer`
- `TenantRestrictionTester`
- `main`

## Collaborators

- `config`
- `client.client.LiteLLMClient`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/services/litellm_service/test/__init__.py` | This is an empty __init__.py file that marks the test directory as a Python package, allowing tes… | — |
| `src/reinvention_ai_integration_hub/services/litellm_service/test/testcomparisonsdkandproxy.py` | This test file compares the performance of LiteLLM's SDK and Proxy connectors by running multiple… | `PerformanceComparison`, `main` |
| `src/reinvention_ai_integration_hub/services/litellm_service/test/testdifferentmodelusingproxy.py` | This file is a test script that demonstrates multi-model LLM routing through a LiteLLM proxy. It… | `MultiModelProxyTester`, `main` |
| `src/reinvention_ai_integration_hub/services/litellm_service/test/testsummarizer.py` | This file provides a command-line tool and service for summarizing agent-customer transcripts usi… | `TranscriptSummarizer`, `main` |
| `src/reinvention_ai_integration_hub/services/litellm_service/test/testtenantrestrictions.py` | Test suite for validating tenant-based model access restrictions in a multi-tenant LiteLLM deploy… | `TenantRestrictionTester`, `main` |
| `src/reinvention_ai_integration_hub/services/litellm_service/test/testthrottling.py` | This file is a test script that validates LiteLLM service rate limiting and throttling behavior b… | — |

---

See also: [Modules index](index.md) — every module in this run.
