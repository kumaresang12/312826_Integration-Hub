# Module — `bruno-collection/Marketplace API` (LLD)

The `bruno-collection/Marketplace API` module holds a single Postman collection artifact that documents a GraphQL query for retrieving OAuth secret details from AWS Secrets Manager. Its public surface exports one query definition, `fetchSecretDetails`, which targets a contribution-ID-based lookup against the Model Context Protocol endpoint. With zero fan-in and zero fan-out, this module functions as a documentation leaf—no other module consumes it, and it imports nothing from the codebase.

Because the artifact is a JSON collection rather than executable source, the module sits entirely outside the runtime dependency graph. It serves API contract documentation and manual testing workflows, offering teams a reference for the Marketplace API's secret-retrieval capability without coupling to implementation modules. The isolation means changes here won't ripple into builds or deployments, though it also means automated contract tests cannot directly parse or validate the collection without tooling external to the repository.

For the file manifest and storage details, see the **Codebase Guide** entry for `bruno-collection/Marketplace API`, which enumerates the single Postman collection JSON and its structure.

_Domain hint: `Marketplace API testing / OAuth secret management`_

## Responsibility

Contains a Postman collection for the Marketplace API, defining a GraphQL query (`fetchSecretDetails`) that retrieves OAuth secret details for a given contribution ID from AWS Secrets Manager via the Model Context Protocol (MCP). It serves as an API testing/documentation artifact rather than executable code, isolated from other modules in the repository.

## At a glance

| Dimension | Value |
|---|---|
| Files | 1 |
| Public surface | 1 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `fetchSecretDetails`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `bruno-collection/Marketplace API/Marketplace API.postman_collection.json` | This file is a Postman collection defining a GraphQL API endpoint for the Marketplace API. It pro… | `fetchSecretDetails`, `HTTP 200 status`, `GraphQL response with OAuth credentials` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/bruno__collection__marketplace__api.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
