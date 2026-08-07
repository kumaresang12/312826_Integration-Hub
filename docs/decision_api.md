# Integration Hub Role Access Verification
OPA Policy Repo- `https://github.com/Accenture-NEU/312826_OPA_Policies`

Decision API Repo- `https://github.com/Accenture-NEU/312826_sre-sec-and-gov-control-plane-api`

This document captures the current Integration Hub API access model for tenant `riai-sec` and explains how to verify it.

Policy source:
- `opa/data/v1/tenants/riai-sec/product_rules/integration_hub.json`

## Role Model

- `viewer`: ASK mode only
- `manager`: ASK + Agent + Execute modes
- Execute operations are manager-only

## Mode Mapping

- ASK mode
	- Health/read endpoints needed for chat workflows
	- Chat completion endpoints (streaming and non-streaming)
	- Evaluation lookup
- Agent mode
	- Agent listing and agent details/registration endpoints
- Execute mode
	- Journey creation, updates, execution stream, reconnect stream, plan operations, and related sub-resources

## Endpoint Matrix

| Method | Endpoint | Mode | manager | viewer | Notes |
|---|---|---|---|---|---|
| GET | `/` | ASK | Yes | No | Root health/info route |
| GET | `/health` | ASK | Yes | No | Journey Builder health route |
| GET | `/execution/health` | ASK | Yes | Yes | Execution Service health route |
| GET | `/v1/models` | ASK | Yes | Yes | Model listing |
| GET | `/v1/agents` | Agent | Yes | No | List agents |
| POST | `/v1/agents` | Agent | Yes | No | Upload/register agent |
| GET | `/v1/agents/{agent_id}` | Agent | Yes | No | Get agent by id |
| POST | `/v1/agents/{agent_id}` | Agent | Yes | No | Allowed by manager wildcard method set |
| PATCH | `/v1/agents/{agent_id}` | Agent | Yes | No | Allowed by manager wildcard method set |
| PUT | `/v1/agents/{agent_id}` | Agent | Yes | No | Allowed by manager wildcard method set |
| DELETE | `/v1/agents/{agent_id}` | Agent | Yes | No | Allowed by manager wildcard method set |
| POST | `/v1/chat/completions` | ASK | Yes | Yes | Non-streaming chat completion |
| POST | `/v1/chat/completions/stream` | ASK | Yes | Yes | Streaming chat completion |
| POST | `/v1/chat/cache/invalidate` | Execute | Yes | No | Cache invalidation |
| GET | `/v1/evaluations/{chat_id}` | ASK | Yes | Yes | Evaluation result lookup |
| POST | `/v1/journeys` | Execute | Yes | No | Create journey |
| GET | `/v1/journeys/{journey_id}` | Execute | Yes | No | Get journey state |
| GET | `/v1/journeys/{journey_id}/payload` | Execute | Yes | No | Get journey payload |
| PATCH | `/v1/journeys/{journey_id}` | Execute | Yes | No | Update journey |
| DELETE | `/v1/journeys/{journey_id}` | Execute | Yes | No | Cancel journey |
| GET | `/v1/journeys/{journey_id}/stream` | Execute | Yes | No | Read-only event stream |
| GET | `/v1/journeys/{journey_id}/context` | Execute | Yes | No | Get journey context |
| POST | `/v1/journeys/{journey_id}/input` | Execute | Yes | No | Send HITL/user input |
| POST | `/v1/journeys/{journey_id}/execute/stream` | Execute | Yes | No | Execute stream |
| GET | `/v1/journeys/{journey_id}/steps/{step_id}` | Execute | Yes | No | Get step result |
| PUT | `/v1/journeys/{journey_id}/steps/{step_id}/output` | Execute | Yes | No | Allowed by manager wildcard method set |
| POST | `/v1/journeys/{journey_id}/plan/attach` | Execute | Yes | No | Planning operation |
| POST | `/v1/journeys/{journey_id}/plan/approve` | Execute | Yes | No | Planning operation |
| POST | `/v1/journeys/{journey_id}/plan/reject` | Execute | Yes | No | Planning operation |
| POST | `/v1/journeys/{journey_id}/plan/replan` | Execute | Yes | No | Planning operation |
| POST | `/v1/journeys/{journey_id}/plan/thinking-state` | Execute | Yes | No | Planning operation |
| POST | `/v1/journeys/{journey_id}/plan/indicative-context` | Execute | Yes | No | Planning operation |
| POST | `/v1/journeys/{journey_id}/plan/complete` | Execute | Yes | No | Planning operation |
| GET | `/v1/chat/journeys/{journey_id}/reconnect/stream` | Execute | Yes | No | Reconnect to journey execution stream |
| POST | `/v1/chat/journeys/{journey_id}/reconnect/stream` | Execute | Yes | No | Allowed by manager wildcard method set |
| PATCH | `/v1/chat/journeys/{journey_id}/reconnect/stream` | Execute | Yes | No | Allowed by manager wildcard method set |
| PUT | `/v1/chat/journeys/{journey_id}/reconnect/stream` | Execute | Yes | No | Allowed by manager wildcard method set |
| DELETE | `/v1/chat/journeys/{journey_id}/reconnect/stream` | Execute | Yes | No | Allowed by manager wildcard method set |

## Current Policy Implementation Notes

Configured role keys:
- `manager`
- `viewer`

Configured API patterns:
- `manager` includes:
	- `/`, `/health`, `/execution/health`, `/v1/models`
	- `/v1/agents` with methods `GET`, `POST`
	- `/v1/agents/*` with methods `GET`, `POST`, `PATCH`, `PUT`, `DELETE`
	- `/v1/chat/completions`, `/v1/chat/completions/stream`
	- `/v1/chat/cache/invalidate`
	- `/v1/evaluations/*`
	- `/v1/journeys`, `/v1/journeys/*` with methods `GET`, `POST`, `PATCH`, `PUT`, `DELETE`
	- `/v1/chat/journeys/*` with methods `GET`, `POST`, `PATCH`, `PUT`, `DELETE`
- `viewer` includes ASK-only:
	- `/execution/health`, `/v1/models`
	- `/v1/chat/completions`, `/v1/chat/completions/stream`
	- `/v1/evaluations/*`

Wildcard behavior used by policy engine:
- `/*` matches any child path under the prefix.
- Example: `/v1/journeys/*` covers nested paths like `/v1/journeys/{id}/execute/stream` and `/v1/journeys/{id}/steps/{step_id}/output`.
- Example: `/v1/chat/journeys/*` covers nested paths like `/v1/chat/journeys/{id}/reconnect/stream`.
- For `/v1/chat/journeys/{id}/reconnect/stream`, policy access allows `GET`, `POST`, `PATCH`, `PUT`, and `DELETE` for `manager` and denies all methods for `viewer`. The service route may support only `GET` at runtime.

## Quick Verification Checklist

Use OPA decision input with same `tenant_id`, `jwt`, and `identity.roles`, then vary `api.uri` and `api.action`.

Expected outcomes:
- Viewer allow:
	- `POST /v1/chat/completions`
	- `POST /v1/chat/completions/stream`
	- `GET /v1/models`
	- `GET /v1/evaluations/<id>`
- Viewer deny:
	- `GET /v1/agents`
	- `POST /v1/agents`
	- `GET /v1/agents/<agent_id>`
	- `POST /v1/agents/<agent_id>`
	- `PATCH /v1/agents/<agent_id>`
	- `PUT /v1/agents/<agent_id>`
	- `DELETE /v1/agents/<agent_id>`
	- `POST /v1/journeys`
	- `POST /v1/journeys/<id>/execute/stream`
	- `GET`, `POST`, `PATCH`, `PUT`, `DELETE /v1/chat/journeys/<id>/reconnect/stream`
	- `POST /v1/chat/cache/invalidate`
- Manager allow:
	- All endpoints in the matrix above (subject to valid tenant/product/JWT checks)
	- `GET`, `POST`, `PATCH`, `PUT`, `DELETE /v1/chat/journeys/<id>/reconnect/stream`

If a request is denied, check `reasons[].code` for `API_ACCESS_DENIED` and confirm role name/value in `input.identity.roles` matches exactly (`manager` or `viewer`).
