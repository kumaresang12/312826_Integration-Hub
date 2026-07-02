# Module — `bruno-collection/Marketplace API`

_Domain hint: `Marketplace API testing / OAuth secret management`_

## Responsibility

Contains a Postman collection for the Marketplace API, defining a GraphQL query (`fetchSecretDetails`) that retrieves OAuth secret details for a given contribution ID from AWS Secrets Manager via the Model Context Protocol (MCP). It serves as an API testing/documentation artifact rather than executable code, isolated from other modules in the repository.

## Public surface

- `fetchSecretDetails`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `bruno-collection/Marketplace API/Marketplace API.postman_collection.json` | This file is a Postman collection defining a GraphQL API endpoint for the Marketplace API. It pro… | `fetchSecretDetails`, `HTTP 200 status`, `GraphQL response with OAuth credentials` |

---

See also: [Modules index](index.md) — every module in this run.
