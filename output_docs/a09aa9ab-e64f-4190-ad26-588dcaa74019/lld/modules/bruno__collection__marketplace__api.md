# Module — `bruno-collection/Marketplace API` (LLD)

The `bruno-collection/Marketplace API` directory houses a single Postman collection artifact that documents and enables manual testing of the Marketplace API's `fetchSecretDetails` GraphQL query. This query retrieves AWS Secrets Manager secret details for a given contribution ID via the Model Context Protocol (MCP). The module exposes one public surface element—`fetchSecretDetails`—reflecting its narrow scope as a testing utility rather than application logic. With zero fan-in and zero fan-out, this module sits in complete isolation from the runtime codebase graph, signaling that it functions as standalone API documentation and exploratory tooling for developers interacting with secrets management infrastructure.

Because this module has no collaborators or dependents, it carries no coupling risk and imposes no architectural constraints on the rest of the system. The isolation simplifies maintenance: changes to the collection JSON do not ripple through dependent modules, and the module itself never breaks due to upstream refactoring. For engineers onboarding to the Marketplace API's secrets-retrieval capabilities, this collection offers a self-contained reference that can be imported directly into Bruno or Postman clients for ad-hoc querying.

For a complete file listing and domain context, consult the Codebase Guide entry for `bruno-collection/Marketplace API`.

_Domain hint: `Marketplace API testing / secrets management integration`_

## Responsibility

Provides a Bruno/Postman collection artifact for manually testing the Marketplace API, specifically a GraphQL `fetchSecretDetails` query that retrieves AWS Secrets Manager secret details for a given contribution ID via MCP. This module is isolated in the codebase graph and serves as standalone API testing and documentation tooling rather than runtime code.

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
| `bruno-collection/Marketplace API/Marketplace API.postman_collection.json` | This file defines a Postman collection for the Marketplace API, containing a GraphQL request that… | `fetchSecretDetails` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/bruno__collection__marketplace__api.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
