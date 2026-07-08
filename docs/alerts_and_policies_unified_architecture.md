# Alerts and Policies — Unified Architecture

> How the Integration Hub treats **policies** and **alerts** as **one governance
> framework with two categories**, why they behave differently, and the distinct
> flows each one drives.
>
> Companion docs: [`EM_PolicyEngine_Architecture_Guide.md`](./EM_PolicyEngine_Architecture_Guide.md)
> (full system reference) and [`common_policy_engine_api.md`](./common_policy_engine_api.md)
> (CPE API). This document is the focused, "how do alerts and policies fit together"
> explainer.

---

## Table of contents

1. [The one-sentence model](#1-the-one-sentence-model)
2. [Why unify, and what stays separate](#2-why-unify-and-what-stays-separate)
3. [Policy vs Alert — side by side](#3-policy-vs-alert--side-by-side)
4. [Two layers: definitions (CPE) vs instances (EM)](#4-two-layers-definitions-cpe-vs-instances-em)
5. [Two independent enforcement axes](#5-two-independent-enforcement-axes)
6. [Data model](#6-data-model)
7. [The flows](#7-the-flows)
   - [Flow A — Definition lifecycle & approval](#flow-a--definition-lifecycle--approval)
   - [Flow B — Policy-category enforcement (the block gate)](#flow-b--policy-category-enforcement-the-block-gate)
   - [Flow C — Alert-category instance lifecycle](#flow-c--alert-category-instance-lifecycle)
   - [Flow D — Worked example: a blocking PII alert](#flow-d--worked-example-a-blocking-pii-alert)
8. [Document-level alerts, collection-level rollup](#8-document-level-alerts-collection-level-rollup)
9. [API surface by category](#9-api-surface-by-category)
10. [Configuration](#10-configuration)
11. [Glossary](#11-glossary)

---

## 1. The one-sentence model

**A single definition store in the Common Policy Engine (CPE) holds every rule; a
`category` field marks each rule as either a `policy` or an `alert`, and that one
field is what changes the behavior downstream.**

- `policy` = a governance rule that runs automatically and can **block** ingestion.
- `alert` = a systematic, "open by nature" watch rule that **requires human approval
  before it is allowed to run**, and whose findings are surfaced as reviewable alert
  instances.

Both are authored, versioned, and evaluated through the exact same engine. The
category is carried end-to-end: it lives on the CPE **definition**, on every
**evaluation result/violation**, and on every EM **alert instance** that a violation
produces.

---

## 2. Why unify, and what stays separate

Before unification, "policies" (governance rules) and "alerts" (monitoring signals)
were separate concepts with separate plumbing. Unifying them means:

- **One authoring surface, one rule engine, one audit trail.** Adding a new watch
  rule is the same act as adding a governance rule — you just set `category='alert'`.
- **Consistent tenancy, versioning, and enforcement mapping** for both.

What deliberately stays separate (the two-layer split, see §4):

- **CPE owns definitions** (the reusable rule + its approval lifecycle). CPE is
  stateless about what actually happened in any collection.
- **EM owns instances** (the concrete alert rows raised against real documents), with
  foreign keys back to collections and files.

```mermaid
flowchart LR
  subgraph CPE ["Common Policy Engine :8096 — DEFINITIONS"]
    tpl["policy_templates<br/>category = policy | alert<br/>approval_status"]
    appr["approve / reject API"]
    appr --> tpl
  end
  subgraph EM ["Enterprise Memory :8095 — INSTANCES"]
    scan["policy-scan / ingest guard"]
    alerts["em_alerts<br/>category + dataset/document FKs"]
    agg["collection aggregation API + UI"]
    scan --> alerts --> agg
  end
  tpl -->|"evaluate/scan returns violations tagged with category"| scan
```

---

## 3. Policy vs Alert — side by side

Both are rows in the same CPE `policy_templates` table and both flow through the same
evaluator. Only the marked differences below are category-driven.

| Aspect | `category = policy` | `category = alert` |
|---|---|---|
| Intent | Governance rule enforced automatically | Systematic static watch rule, "open by nature" |
| Approval | Not required — runs when `active` | **Required** — created `pending`, must be approved before it runs |
| Runs in evaluate/scan when | `lifecycle='active'` and `enabled` | `lifecycle='active'` and `enabled` **and** `approval_status='approved'` |
| Default action | Whatever is authored (`block`, `alert`, `log`, …) | Typically `alert` (non-blocking) — but **can be `block`** |
| Can block cognify? | Yes, if `action=block` | Yes, if `action=block` (its instance is tagged `blocking`) |
| Produces an EM alert instance? | Yes when it violates and alerting is on | Yes when it violates |
| Approval lifecycle owner | n/a | CPE definition (`approval_status`, `approved_by`, `approved_at`) |
| Instance origin marker | `em_alerts.category = 'policy'` | `em_alerts.category = 'alert'` |

Key clarity point: **category controls *authoring/approval* behavior; `action`
controls *enforcement* behavior.** They are independent. An `alert`-category rule with
`action=block` is a legitimate, common combination (see [Flow D](#flow-d--worked-example-a-blocking-pii-alert)).

The approval gate is enforced in `evaluate_request()`:

```42:53:Policy-Service/server/evaluate.py
    for tpl in templates:
        if tpl.lifecycle != "active":
            continue
        if tpl.category == "alert" and tpl.approval_status != "approved":
            logger.info(
                "skipping alert-category policy %s (approval_status=%s)",
                tpl.policy_id,
                tpl.approval_status,
            )
            continue
        gated.append(tpl)
```

And a freshly-created alert definition is forced back to `pending` unless it carries an
explicit approver (so alerts cannot be born pre-approved by accident):

```74:85:Policy-Service/server/models.py
    @model_validator(mode="after")
    def _alerts_open_by_default(self) -> "PolicyCreateRequest":
        # Alert-category definitions are systematic static rules that require an
        # approval step; a freshly created alert (no approver recorded) is pending.
        if (
            self.category == "alert"
            and self.approval_status == "approved"
            and not self.approved_by
            and not self.approved_at
        ):
            self.approval_status = "pending"
        return self
```

---

## 4. Two layers: definitions (CPE) vs instances (EM)

| | CPE (Policy Engine) | EM (Enterprise Memory) |
|---|---|---|
| Owns | **Definitions** — the reusable rule templates | **Instances** — concrete findings raised against documents |
| Table | `policy.policy_templates` | `em.em_alerts` (+ `em.em_alert_events`) |
| Stateful about a collection? | No (stateless brain) | Yes (rows tied to collections/files) |
| Category on it? | Yes (`policy` \| `alert`) | Yes (origin `policy` \| `alert`) |
| Approval lifecycle? | Yes (alert definitions) | No (instances use open/ack/resolved) |
| Analogy | The "rule book" | The "incidents raised by the rule book" |

The two layers connect through the CPE result contract: every `PolicyResultOut` and
`PolicyViolationOut` carries `category`, and EM's mappers copy that category (plus the
firing `policy_id` as `definition_id`) onto the `em_alerts` row it creates.

---

## 5. Two independent enforcement axes

This is the most common source of confusion, so it is called out explicitly. There are
**two separate "states"** in play and they do not overlap:

```mermaid
flowchart TB
  subgraph axis1 [Axis 1 — CPE enforcement, decides the cognify gate]
    a1["action: block | alert | flag_redact | flag_notify | log"]
    a2["enforcement.on_violation: allow | alert | block"]
    a3["aggregate_action across a scan: allow | alert | block"]
    a1 --> a2 --> a3
  end
  subgraph axis2 [Axis 2 — EM instance lifecycle, decides operator workflow]
    b1["status: open"]
    b2["acknowledged"]
    b3["resolved / dismissed"]
    b1 --> b2 --> b3
  end
```

- **Axis 1 (CPE action → enforcement):** decides whether a violation is `block`, `alert`,
  or `allow`. A `block` violation is what closes the **cognify gate**.
- **Axis 2 (EM alert status):** the operator workflow of an already-raised alert
  (`open` → `acknowledged` → `resolved`/`dismissed`).

They meet at exactly one point: **the cognify gate counts `open` blocking alerts.** A
blocking alert holds the gate while `status='open'`; approving/resolving it (Axis 2)
moves it off `open`, which opens the gate. See [Flow D](#flow-d--worked-example-a-blocking-pii-alert).

`action → enforcement` mapping (`Policy-Service/server/action_map.py`):

| PolicyAction | EnforcementAction | Blocks cognify? |
|---|---|---|
| `block` | `block` | Yes (instance tagged `blocking`) |
| `alert` | `alert` | No |
| `flag_redact` | `alert` | No |
| `flag_notify` | `alert` | No |
| `log` | `allow` | No |

---

## 6. Data model

### 6.1 CPE definition — `policy.policy_templates`

Category + approval columns (the unification additions) alongside the existing rule
fields. PK is `(policy_id, tenant_id)`; tenant rows override the platform-default `*` row.

| Column | Type | Purpose |
|---|---|---|
| `policy_id`, `tenant_id` | TEXT (PK) | Identity; `*` = platform default |
| `stage` | TEXT | `upload` \| `ingestion` \| `retrieval` \| `generation` |
| `rule_type` | TEXT | Which evaluator runs (e.g. `pii_scan`, `duplicate_content`) |
| `parameters` | JSONB | Rule inputs (entities, thresholds, …) |
| `action` | TEXT | `block` \| `alert` \| `flag_redact` \| `flag_notify` \| `log` |
| `enforcement` | JSONB | `{on_violation: allow\|alert\|block}` derived from `action` |
| `signal_class` | TEXT | `raw` \| `vector` \| `graph` \| `metadata` (scan-phase routing) |
| `enabled`, `lifecycle` | BOOL / TEXT | `enabled`; `active` \| `review` |
| **`category`** | TEXT | **`policy` \| `alert`** |
| **`approval_status`** | TEXT | **`pending` \| `approved` \| `rejected`** (matters for `alert`) |
| **`approved_by`, `approved_at`** | TEXT / TIMESTAMPTZ | Approval audit |

### 6.2 EM instance — `em.em_alerts`

Redesigned so each alert is **per document** with real relationships, plus the origin
category and the firing definition id (`Cognee-Enterprise-Memory/server/alerts/store.py`):

| Column | Type | Purpose |
|---|---|---|
| `uid` (PK) | TEXT | Alert id (`AL-NNNNNN`) |
| `fingerprint` (UQ) | TEXT | Dedup key — document + definition scoped |
| **`category`** | TEXT | Origin: `alert` \| `policy` |
| **`collection_name`** | TEXT FK → `em_collections(name)` | Owning collection |
| **`dataset_id`** | TEXT | Public `EM-DS-NNNNNN` |
| **`document_pk`** | BIGINT FK → `em_files(id)` | The specific document |
| **`docset_id`** | TEXT | Stable per-document handle (assigned at upload) |
| **`definition_id`** | TEXT | CPE `policy_id` that fired |
| `type`, `sub_type`, `severity`, `status`, `stage` | TEXT | Classification + lifecycle |
| `tags` | JSONB | Includes `"blocking"` when the alert gates cognify |
| `document`, `collection` | TEXT | Legacy display labels (kept for back-compat) |

`status` values: `open` → `acknowledged` → `resolved` \| `dismissed`.

```mermaid
erDiagram
  em_collections ||--o{ em_files : "1..N"
  em_files ||--o{ em_alerts : "1..N (document-level)"
  em_collections ||..o{ em_alerts : "aggregate: GROUP BY collection_name"
  policy_templates ||..o{ em_alerts : "definition_id (origin)"
  em_collections {
    text name PK
    text external_id
  }
  em_files {
    bigint id PK
    text docset_id
    text collection_name
  }
  em_alerts {
    text uid PK
    text category
    text collection_name FK
    bigint document_pk FK
    text docset_id
    text definition_id
    text status
    jsonb tags
  }
  policy_templates {
    text policy_id PK
    text category
    text approval_status
  }
```

---

## 7. The flows

Four flows tell the whole story: how a definition becomes runnable (A), how a policy
enforces (B), how an alert instance lives (C), and a worked end-to-end example that
combines them (D).

### Flow A — Definition lifecycle & approval

How a rule in CPE becomes eligible to run. This is where `category` matters most.

```mermaid
flowchart TD
  create["Author creates definition in CPE"]
  create --> cat{"category?"}
  cat -->|"policy"| pactive["approval_status = approved (implicit)"]
  cat -->|"alert"| pending["approval_status = pending<br/>(forced by model validator)"]
  pending --> review["Reviewer calls POST /v1/policies/{id}/approve"]
  review --> approved["approval_status = approved"]
  pending -.->|"POST .../reject"| rejected["approval_status = rejected (never runs)"]
  pactive --> runs{"eligible to run?"}
  approved --> runs
  runs -->|"enabled AND lifecycle=active (AND approved for alerts)"| yes["Included in evaluate / scan"]
  runs -->|"otherwise"| no["Skipped"]
```

- A `policy` definition is runnable as soon as it is `enabled` + `active`.
- An `alert` definition is created `pending` and is **skipped by evaluate/scan** until a
  reviewer approves it. Rejected definitions never run.

### Flow B — Policy-category enforcement (the block gate)

The automatic governance path. Nothing reaches the real knowledge graph until required
policy stages are scanned and there are no open blocking alerts.

```mermaid
sequenceDiagram
  participant C as Client
  participant EM as EM
  participant CPE as Policy Engine
  participant COG as Upstream Cognee
  C->>EM: upload files (land in draft store)
  C->>EM: POST /collections/{id}/policy-scan
  EM->>CPE: POST /v1/scan (raw + vector phases)
  CPE-->>EM: results with per-policy action + aggregate_action
  EM->>EM: map violations -> em_alerts (block ones tagged "blocking")
  C->>EM: POST /collections/{id}/cognify
  EM->>EM: validate_cognify_policy_gate
  alt required stage missing OR open blocking alert
    EM-->>C: 422 — resolve blocking alerts / run scan first
  else gate open
    EM->>COG: promote drafts -> final, real cognify
    EM-->>C: 202 running
  end
```

The gate has two conditions, both must pass:
1. Every file has all required `stages_done` (upload / ingestion, per attached policies).
2. `count_open_blocking_alerts_for_collection == 0`.

### Flow C — Alert-category instance lifecycle

Once an approved alert definition fires, EM raises a **per-document** instance and the
operator works it. The collection view is an aggregation over these document rows.

```mermaid
stateDiagram-v2
  [*] --> open: violation raised (per document)
  open --> acknowledged: acknowledge
  acknowledged --> resolved: resolve
  open --> resolved: resolve
  open --> dismissed: dismiss
  resolved --> [*]
  dismissed --> [*]
  note right of open
    If tagged "blocking",
    holds the cognify gate
    while status = open
  end note
```

- Instances are deduplicated by a document + definition scoped `fingerprint`, so two
  different definitions hitting the same document produce two distinct alerts.
- Non-blocking alerts (`action` ≠ `block`) never gate cognify — they are review signals.

### Flow D — Worked example: a blocking PII alert

This ties categories, actions, and both enforcement axes together. Scenario: a PII watch
rule authored as `category='alert'`, `action='block'`.

```mermaid
sequenceDiagram
  participant Rev as Reviewer
  participant CPE as Policy Engine
  participant C as Client
  participant EM as EM
  Rev->>CPE: approve PII alert definition (category=alert)
  Note over CPE: now eligible to run (approved)
  C->>EM: upload doc with PII (draft)
  C->>EM: POST /collections/{id}/policy-scan
  EM->>CPE: POST /v1/scan
  CPE-->>EM: pii_scan violated, action=block
  EM->>EM: raise em_alerts row, tags += "blocking", status=open
  C->>EM: POST /collections/{id}/cognify
  EM-->>C: 422 "resolve N blocking alert(s) before cognify"
  C->>EM: resolve (or acknowledge) the alert
  Note over EM: status leaves "open" -> gate no longer counts it
  C->>EM: POST /collections/{id}/cognify
  EM-->>C: 202 running (gate open)
```

Which knob did what:
- `category=alert` → the definition needed **approval** before it could run (Flow A).
- `action=block` → its violation instance is tagged `blocking` (Axis 1).
- `status open→resolved` → the operator action that opens the gate (Axis 2).

---

## 8. Document-level alerts, collection-level rollup

Alerts are stored at the **finest granularity that carries a foreign key** — one row per
`(document, definition)` — and the collection view is **derived by aggregation**, not by a
separate collapsed row. This is what lets the UI show a single collection-level card that
expands into per-document detail.

- Per-document rows: `document_pk` / `docset_id` identify the exact file; `category` and
  `definition_id` identify the origin rule.
- Collection rollup endpoint: `GET /api/v1/collections/{id}/alerts` →
  `aggregate_for_collection()` returns totals plus breakdowns by
  `category` / `type` / `severity` / `status` / `rule`, and a `per_document` list for
  drill-down (`Cognee-Enterprise-Memory/server/alerts/store.py`).

```mermaid
flowchart TB
  d1["doc A — alert (pii)"]
  d2["doc A — policy (duplicate)"]
  d3["doc B — alert (pii)"]
  roll["GET /collections/{id}/alerts<br/>GROUP BY collection_name"]
  d1 --> roll
  d2 --> roll
  d3 --> roll
  roll --> card["Collection card:<br/>by_category {alert:2, policy:1}<br/>+ per_document drill-down"]
```

---

## 9. API surface by category

### CPE (definitions) — `http://localhost:8096`

| Method | Path | Category relevance |
|---|---|---|
| GET | `/v1/policies?tenant_id=&stage=&category=` | Filter definitions by `policy` \| `alert` |
| POST | `/v1/policies` | Create; `alert` starts `pending` |
| PATCH | `/v1/policies/{policy_id}` | Update action/severity/params/`category` |
| **POST** | **`/v1/policies/{policy_id}/approve`** | **Approve an alert definition so it runs** |
| **POST** | **`/v1/policies/{policy_id}/reject`** | **Reject (keeps it out of evaluate/scan)** |
| POST | `/v1/evaluate`, `/v1/scan` | Results carry `category` per policy + violation |

### EM (instances) — `http://localhost:8095/api/v1`

| Method | Path | Category relevance |
|---|---|---|
| GET | `/alerts?category=&collection=&dataset_id=` | List instances filtered by origin category |
| GET | `/alerts/summary` | Global cards + by-type/severity/status |
| GET | `/alerts/{uid}` | Instance detail + activity log |
| POST | `/alerts/{uid}/acknowledge` \| `/resolve` \| `/dismiss` | Axis-2 lifecycle (opens the gate for blocking alerts) |
| **GET** | **`/collections/{id}/alerts`** | **Collection rollup + per-document drill-down** |
| POST | `/collections/{id}/policy-scan` | Runs definitions, raises instances |
| POST | `/collections/{id}/cognify` | Gated by open blocking alerts |

---

## 10. Configuration

The unified flows are active in the recommended posture:

| Var (EM) | Default | Effect |
|---|---|---|
| `EM_POLICY_ENGINE_ENABLED` | `false` → set `true` | Delegate rule decisions to CPE |
| `EM_POLICY_SCAN_ENABLED` | `true` | Draft-first + gated cognify |
| `EM_DRAFT_STORE_ENABLED` | `true` | MinIO draft/final stores |
| `EM_DEFAULT_TENANT_ID` | `em_tenant_1` | Fallback tenant for definitions |

| Var (CPE) | Default | Effect |
|---|---|---|
| `POLICY_SEED_ON_STARTUP` | `true` | Seed default templates (policy + sample alert categories) |
| `POLICY_DB_SCHEMA` | `policy` | Definition store schema |

Seeded alert-category definitions ship pre-approved (with an explicit `approved_by`) so
the flow works out-of-the-box after a reset; user-created alert definitions still start
`pending` and require approval.

---

## 11. Glossary

| Term | Meaning |
|---|---|
| **Definition** | A reusable rule template in CPE (`policy_templates`). |
| **Instance** | A concrete alert row in EM (`em_alerts`) raised by a definition. |
| **Category** | `policy` (auto-enforced) vs `alert` (approval-gated watch rule). Lives on both definitions and instances. |
| **Action** | The authored enforcement intent (`block`, `alert`, `flag_redact`, `flag_notify`, `log`). |
| **Enforcement / aggregate action** | Runtime decision `allow` \| `alert` \| `block`; `block` closes the cognify gate. |
| **Approval status** | `pending` \| `approved` \| `rejected` — only meaningful for `alert` definitions. |
| **Blocking alert** | An EM instance tagged `blocking`; holds the cognify gate while `status='open'`. |
| **Cognify gate** | `validate_cognify_policy_gate` — refuses cognify if required stages are unscanned or open blocking alerts exist. |
| **Two enforcement axes** | Axis 1 = CPE action/enforcement (gate); Axis 2 = EM alert status (operator workflow). They meet only at "open blocking alert". |

---

*Generated from source under `Policy-Service/server` (definitions, approval, evaluate)
and `Cognee-Enterprise-Memory/server/alerts` + `server/policy_pipeline.py` (instances,
gate). Keep in sync when the category/approval model, the gate, or the mappers change.*
