# Module — `bruno-collection/Marketplace API` (LLD)

The `bruno-collection/Marketplace API` module is an isolated tooling artifact that packages a Postman/Bruno collection definition for manual exploration of the Marketplace API's GraphQL surface. Its sole file, `Marketplace API.postman_collection.json`, exports a `fetchSecretDetails` query designed to retrieve OAuth client configuration and API headers from AWS Secrets Manager. With zero module-level fan-in and fan-out, this directory exists outside the runtime dependency graph—its two collaborators (AWS Secrets Manager and the GraphQL endpoint) are external HTTP resources invoked only through the collection's requests, not programmatic imports.

The public surface consists of the collection metadata itself and the `fetchSecretDetails` operation signature, which serves as a reference template for credential retrieval workflows during local testing. Because this is a collection artifact rather than source code, it carries no direct dependents within the codebase; teams import the JSON into their HTTP client of choice to execute ad-hoc queries. This positioning makes the module a leaf in the logical architecture but not a compilable unit, so its utility hinges entirely on keeping the GraphQL schema synchronized with the query shape defined here.

For the file manifest and detailed purpose of `Marketplace API.postman_collection.json`, see the Codebase Guide entry for this module.

_Domain hint: `Marketplace API testing / secrets retrieval tooling`_

## Responsibility

Provides a Bruno/Postman collection definition for the Marketplace API, exposing a GraphQL `fetchSecretDetails` query used to retrieve AWS Secrets Manager credentials (OAuth client configuration and API headers). This is an isolated tooling artifact intended for manual API exploration and testing rather than runtime code integration.

## At a glance

| Dimension | Value |
|---|---|
| Files | 1 |
| Public surface | 2 symbol(s) |
| Collaborators | 2 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `Marketplace API collection`
- `fetchSecretDetails`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `bruno-collection/Marketplace API/Marketplace API.postman_collection.json` | Defines a Postman collection for the Marketplace API, providing a GraphQL query interface to fetc… | `Marketplace API collection`, `fetchSecretDetails query` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/bruno__collection__marketplace__api.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
