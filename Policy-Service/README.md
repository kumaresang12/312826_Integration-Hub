# Common Policy Engine

Standalone service for **policy template management** and **policy execution**.
Enterprise Memory (and future IH / Canvas modules) call this API; alerts stay in EM.

## Quick start

```bash
cd Policy-Service
python -m venv .venv
.venv\Scripts\activate   # Windows
pip install -r requirements.txt
cp .env.example .env
python start_server.py
```

Service: `http://localhost:8096`  
Health: `GET /health`

Requires Postgres (same instance as EM — schema `policy`).

## Architecture & API collection

- **Architecture & implementation guide:** [`docs/ARCHITECTURE.md`](./docs/ARCHITECTURE.md)
- **Postman collection:** [`docs/CommonPolicyEngine.postman_collection.json`](./docs/CommonPolicyEngine.postman_collection.json) (+ [`docs/CommonPolicyEngine.postman_environment.json`](./docs/CommonPolicyEngine.postman_environment.json)). The collection bundles its own variables, so importing it alone is enough; import the environment too if you prefer to switch hosts/tenants.
- **Legacy API notes:** [`../docs/common_policy_engine_api.md`](../docs/common_policy_engine_api.md)
- **Combined EM + CPE integration guide:** [`../docs/EM_PolicyEngine_Architecture_Guide.md`](../docs/EM_PolicyEngine_Architecture_Guide.md)

## API

| Endpoint | Purpose |
|----------|---------|
| `GET /v1/policies?tenant_id=em_tenant_1` | List templates (optionally `&stage=upload`) |
| `POST /v1/evaluate` | Execute policies against inputs |
| `POST /v1/policies` | Upsert template (admin) |

## EM integration

Set in EM `.env`:

```env
EM_POLICY_ENGINE_ENABLED=true
POLICY_ENGINE_URL=http://localhost:8096
```

Collection create requires `tenant_id` (e.g. `em_tenant_1`). Upload evaluation uses policy bindings snapshotted at create time.

## Docker

```bash
podman-compose -f docker-compose.policy.yml up -d
```
