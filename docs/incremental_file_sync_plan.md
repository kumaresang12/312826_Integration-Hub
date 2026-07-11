# Incremental File Sync (Add / Update / Delete) for Cognified Collections

> **Goal in one line:** Let users add, replace, and delete individual files in a collection that has *already* been cognified — and keep the vector store and knowledge graph in sync — **using Cognee's own built-in state management instead of hand-writing node/edge deletion logic.**

---

## 1. The Problem in Plain English

Today, once you upload files and click **Cognify**, Cognee turns them into:

- **Vector chunks** (for semantic search) — stored in Milvus
- **Graph nodes + edges** (entities and their relationships) — stored in Memgraph

Now imagine this everyday scenario:

```
Day 1:  Upload file A + file B  →  Cognify   ✅ graph + vectors built
Day 2:  Delete file A, upload file C  →  Re-cognify
```

**The question:** When file A is deleted, how do we remove *only* file A's vectors and graph nodes — without touching file B — and then add file C cleanly?

**What we do NOT want:** to write our own code that hunts through the graph deleting nodes and edges one by one. That is fragile, error-prone, and can accidentally delete shared entities (e.g. a company name that both file A and file B mention).

**What we DO want:** to let Cognee handle this, because Cognee already tracks *which document created which node/chunk*.

---

## 2. The Key Insight: Cognee Already Tags Everything

Every vector chunk and every graph node/edge that Cognee creates is stamped with:

| Tag | Meaning |
|-----|---------|
| `data_id` | Which **document** produced this chunk/node/edge |
| `dataset_id` | Which **collection** it belongs to |
| `content_hash` | A fingerprint of the file's contents (used for dedup) |

Because of these tags, Cognee can answer *"show me everything that came from file A"* — and delete exactly that, nothing more. Shared entities (referenced by other files) are **kept** and simply "detagged."

**This is the state management we want to reuse.** We do not build it — we call it.

---

## 3. What Cognee Supports Natively (No Custom Code Needed)

These already exist inside the Cognee SDK. We just need to *reach* them over HTTP.

| Action | Cognee Native Function | What It Does Automatically |
|--------|------------------------|----------------------------|
| **Delete one file** | `datasets.delete_data(dataset_id, data_id, mode="soft")` | Removes that file's vector chunks **and** its graph nodes/edges. Keeps entities shared with other files. |
| **Add one file** | `add(data, dataset_name, incremental_loading=True)` | Creates a new document; skips it if the exact same content already exists (fingerprint match). |
| **Re-cognify** | `cognify(datasets=[...], incremental_loading=True)` | Only processes files that are new or changed. Already-built files are **skipped** — no wasted work, no duplicates. |
| **Replace a file** | `update(data_id, new_bytes, dataset_id)` | A convenience wrapper = delete old + add new + re-cognify, in one call. |

### The magic word: `incremental_loading=True`

When this is on, Cognee checks each file's status before working on it:

- File already fully processed? → **Skip it.**
- File new or changed? → **Process only this one.**

This is what makes "add 1 file to a 100-file collection" cost the price of 1 file, not 100.

### Safety note on delete modes

- `mode="soft"` ✅ **(use this)** — removes the file's own content, keeps shared entities alive.
- `mode="hard"` ⚠️ **(avoid)** — also deletes single-reference shared entities; can cause accidental data loss.

---

## 4. What's Missing Today (The Gap)

Cognee has the tools, but **our current plumbing doesn't expose them.** Here's the honest state of each layer:

| Layer | Add file | Cognify | **Delete ONE file** | Delete whole collection |
|-------|:--------:|:-------:|:-------------------:|:-----------------------:|
| **Cognee-Service** (proxy) | ✅ | ✅ | ❌ none | ❌ none |
| **upstream_ext** (our cognee add-ons) | — | ✅ incremental | ❌ **no wrapper** | — |
| **EM backend** (`cognee.py`) | ✅ | ✅ | ❌ **only whole-dataset** | ✅ |
| **EM API** (routers) | ✅ | ✅ | ❌ **no endpoint** | ✅ |

### Two concrete problems

1. **No "delete one file" path exists anywhere.** You can only delete an *entire* collection.
2. **The policy cognify flow wipes and rebuilds everything.** Today, `cognify_with_policy_flow` deletes the whole upstream dataset and re-adds *every* file on *every* cognify. That is the opposite of incremental — it throws away Cognee's state and rebuilds from scratch each time. This must change to unlock incremental behavior.

---

## 5. What We Need to Build (Custom Work — Thin Plumbing Only)

The custom work is **only HTTP plumbing to reach Cognee's native functions.** We write **zero** node/edge deletion logic.

### 5.1 New API — Cognee Upstream side (`upstream_ext`)

We mount a small wrapper on the upstream Cognee server that translates a filename into Cognee's internal `data_id` and calls the native delete.

| New Endpoint | Purpose | Calls Natively |
|--------------|---------|----------------|
| `POST /api/v1/data/delete` | Delete one document from a dataset | `datasets.delete_data(dataset_id, data_id, mode="soft")` |
| `POST /api/v1/data/update` *(optional)* | Replace one document's content | `update(data_id, new_bytes, dataset_id)` |

**Request (delete):**
```json
{
  "dataset_name": "my_collection",
  "filename": "fileA.pdf"
}
```

**What the wrapper does internally:**
1. Look up the document in Cognee's `Data` table by filename / content hash → get its `data_id`.
2. Resolve `dataset_name` → `dataset_id`.
3. Call Cognee's native `delete_data(...)`.
4. Return `{ "status": "deleted", "data_id": "..." }`.

That's it. Cognee removes the vectors and graph pieces for us.

### 5.2 New API — Enterprise Memory (EM) side

| Layer | New Method / Endpoint | Purpose |
|-------|----------------------|---------|
| **EM backend** `cognee.py` | `delete_file(dataset_name, filename)` | POSTs to the new upstream `/data/delete` wrapper |
| **EM router** | `DELETE /api/v1/collections/{id}/files/{filename}` | Public endpoint the UI calls to remove one file |
| **EM store** | remove the matching `em_files` row | Keeps EM's own file bookkeeping in sync |

### 5.3 Change — Make cognify incremental (stop the wipe-and-rebuild)

In `policy_pipeline.py`, **remove the "delete the whole dataset first" step.** Let Cognee's incremental `add` + `cognify` do the work:

- Unchanged files → skipped (already processed)
- New file → processed
- Deleted file → already gone (via the delete endpoint above)

---

## 6. The End-to-End Flow (Your Exact Scenario)

> "Add 2 files → cognify → delete 1 file → add 1 file → re-cognify"

```mermaid
sequenceDiagram
    participant UI as UI / Client
    participant EM as Enterprise Memory
    participant CG as Upstream Cognee
    participant V as Milvus (vectors)
    participant G as Memgraph (graph)

    Note over UI,G: Step 1 — Add file A + file B, then Cognify
    UI->>EM: upload A, B
    EM->>CG: add(A, B)
    UI->>EM: cognify
    EM->>CG: cognify(incremental=true)
    CG->>V: build chunks for A, B
    CG->>G: build nodes/edges for A, B

    Note over UI,G: Step 2 — Delete file A (NEW endpoint)
    UI->>EM: DELETE /collections/{id}/files/A
    EM->>CG: POST /data/delete {filename: A}
    CG->>V: remove A's chunks
    CG->>G: remove A's nodes/edges (keep shared entities)
    EM->>EM: remove A's em_files row

    Note over UI,G: Step 3 — Add file C, re-cognify
    UI->>EM: upload C
    EM->>CG: add(C)
    UI->>EM: cognify
    EM->>CG: cognify(incremental=true)
    CG->>V: build chunks for C only (B skipped)
    CG->>G: build nodes/edges for C only (B untouched)
```

**Final state:** B stays exactly as it was, A is completely gone (vectors + graph), C is freshly added — all handled by Cognee's own state tracking.

---

## 7. Why This Design Is Safe

| Concern | How It's Handled |
|---------|------------------|
| Accidentally deleting shared entities | `mode="soft"` keeps them; only detags |
| Re-processing unchanged files | `incremental_loading=True` skips them |
| Vector/graph drift (one updated, other not) | Cognee updates both in the same native call |
| Writing brittle graph-deletion code | We write **none** — Cognee owns it |
| Duplicate content on re-upload | Content-hash fingerprint dedups automatically |

---

## 8. Native vs. Custom — At a Glance

| Capability | Native (Cognee) | Custom (We Build) |
|------------|:---------------:|:-----------------:|
| Track which file owns which chunk/node | ✅ | |
| Delete one file's vectors + graph | ✅ (`delete_data`) | |
| Preserve shared entities on delete | ✅ | |
| Skip already-processed files | ✅ (`incremental_loading`) | |
| Content-hash dedup | ✅ | |
| **HTTP endpoint to trigger delete** | | ✅ thin wrapper |
| **EM `DELETE /files/{filename}` API** | | ✅ thin endpoint |
| **Sync EM's own `em_files` table** | | ✅ bookkeeping |
| **Turn off wipe-and-rebuild in cognify** | | ✅ config/flow change |

**Bottom line:** ~90% is Cognee doing the heavy lifting. Our job is a thin delete endpoint on each side plus flipping the cognify flow from "rebuild everything" to "incremental."

---

## 9. Backend Compatibility (Already Verified)

Your current setup supports per-document delete scoping correctly:

- **Milvus** — `MILVUS_DATASET_ISOLATION=collection` → each collection has its own vector space; deletes are scoped by `data_id`.
- **Memgraph** — `GRAPH_DATASET_PARTITION=true` + the registered dataset handler → even though Memgraph Community shares one physical graph, Cognee's delete path fetches the correct per-document nodes and removes only those.

No infrastructure changes required.

---

## 10. Implementation Checklist

- [ ] **upstream_ext**: add `POST /api/v1/data/delete` wrapper (filename → `data_id` → `delete_data`)
- [ ] **upstream_ext**: add `POST /api/v1/data/update` wrapper (**required for replace**, see §11)
- [ ] **EM backend** `cognee.py`: add `delete_file(dataset_name, filename)`
- [ ] **EM backend** `cognee.py`: add `replace_file(dataset_name, filename, new_bytes)` (or reuse delete+add)
- [ ] **EM router**: add `DELETE /api/v1/collections/{id}/files/{filename}`
- [ ] **EM upload path**: on re-upload of an existing+cognified filename, delete the old version first (see §11)
- [ ] **EM store**: delete the matching `em_files` row on file removal
- [ ] **EM policy_pipeline**: remove the whole-dataset wipe; rely on incremental `add` + `cognify`
- [ ] **UI** *(optional)*: add a per-file delete button on the collection files view
- [ ] **Postman / API collection**: document the new delete + update endpoints

---

## 11. Replacing a File (Your Scenario: Add 2 → Cognify → Replace 1 → Cognify)

> "I added two files and cognified. Then I replaced one file and cognified again."

**Is this covered by the plan above?** Add ✅ and Delete ✅ are covered. **Replace needs one extra piece** — otherwise you get *stale duplicate data*. Here's why.

### 11.1 The gotcha: a plain re-upload does NOT replace

Cognee identifies a document by a **fingerprint of its contents**, not by its filename:

```
report.pdf (v1)  →  data_id = hash(v1 content)   ← vectors + graph built
report.pdf (v2)  →  data_id = hash(v2 content)   ← DIFFERENT id, because content changed
```

If you just re-upload `report.pdf` (v2) and cognify **without removing v1 first**:

- Cognee sees v2 as a **brand-new document** and builds its vectors + graph.
- v1's vectors and graph nodes are **still there** — orphaned and stale.
- **Result:** both versions coexist → search returns duplicated / contradictory answers.

EM's own `em_files` table has a `UNIQUE (collection_name, filename)` constraint, so re-uploading the same filename updates **EM's bookkeeping row** — but that does **not** touch the old vectors/graph inside Cognee. So EM *looks* correct while the graph is silently doubled.

### 11.2 The rule

> **Replace = delete the old version, THEN add the new one.** Never a silent re-upload.

### 11.3 Two ways to do it

| Approach | How | Notes |
|----------|-----|-------|
| **A. Explicit delete → add** | `DELETE .../files/report.pdf` → upload new `report.pdf` → `cognify(incremental)` | Reuses endpoints already in the plan; two round-trips |
| **B. Native `update()` wrapper** (recommended) | `POST /api/v1/data/update {dataset, filename, new_content}` → cognee's `update(data_id, new_bytes, dataset_id)` | One atomic call = delete_data(old) + add(new) + cognify. No window where old+new coexist |

### 11.4 Recommended: auto-handle it on the upload path

So users don't have to remember to delete first, make the EM upload endpoint smart:

> **On upload, if the filename already exists in the collection AND was already cognified → delete the old `data_id` first, then add the new content.**

This makes "just re-upload the file" behave correctly (a true replace), which is what users expect.

### 11.5 Your exact flow, end to end

```mermaid
sequenceDiagram
    participant UI as UI / Client
    participant EM as Enterprise Memory
    participant CG as Upstream Cognee
    participant V as Milvus (vectors)
    participant G as Memgraph (graph)

    Note over UI,G: Add file A + file B, then Cognify
    UI->>EM: upload A, B
    EM->>CG: add(A, B)
    UI->>EM: cognify
    EM->>CG: cognify(incremental=true)
    CG->>V: chunks for A, B
    CG->>G: nodes/edges for A, B

    Note over UI,G: Replace file A with A' (new content, same name)
    UI->>EM: upload A' (same filename)
    EM->>EM: filename exists + cognified → REPLACE path
    EM->>CG: POST /data/update {filename: A, new bytes}
    CG->>V: remove A's old chunks, add A' chunks
    CG->>G: remove A's old nodes/edges, add A' nodes/edges (shared entities kept)
    EM->>EM: update A's em_files row (new content_hash)

    Note over UI,G: Cognify
    UI->>EM: cognify
    EM->>CG: cognify(incremental=true)
    CG->>V: A' processed; B skipped (unchanged)
    CG->>G: A' processed; B untouched
```

**Final state:** B is exactly as before, A's old version is fully gone (no stale vectors/graph), A' is freshly built — no duplicates.

### 11.6 What must be added specifically for replace

| Item | Status in plan |
|------|----------------|
| `POST /api/v1/data/update` wrapper (upstream_ext) | was **optional** → now **required** for replace |
| EM upload path: detect existing+cognified filename → delete-old-first | **new** — not in original plan |
| `replace_file()` on EM backend (or reuse delete+add) | **new** |

**Answer to your question:** the current doc covers Add and Delete, and *mentions* replace, but does **not** fully cover it — the replace path needs the `/data/update` wrapper (promoted from optional to required) plus the upload-path "delete-old-first" logic above. Those are now added to the checklist (§10) and detailed here.
