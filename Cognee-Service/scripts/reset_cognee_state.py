"""
Cognee Custom Pipeline
======================
Full example wiring a custom Loader → Chunker → Tasks → add_data_points (core).

Layer map:
  MyCustomLoader         → YOUR code    (raw file ingestion)
  MyCustomChunker        → YOUR code    (text segmentation)
  preprocess_task        → YOUR code    (domain cleaning)
  extract_entities       → YOUR code    (LLM extraction via LLMGateway)
  enrich_entities        → YOUR code    (normalise + deduplicate)
  add_data_points        → COGNEE CORE  (writes nodes to graph + vector + relational store)
  extract_dlt_fk_edges   → COGNEE CORE  (builds FK relationship edges between nodes)
  cognee.cognify()       → COGNEE CORE  (builds embeddings + retrieval stack)

Why extract_dlt_fk_edges is required:
  The default cognee pipeline always runs extract_dlt_fk_edges after add_data_points.
  It wires foreign-key relationship edges between stored DataPoint nodes in the graph.
  Without it, graph traversal and multi-hop retrieval will be incomplete.
  Always include it as the last task after add_data_points in any custom pipeline.
"""

import asyncio
import os
from typing import Any, Dict, List
from uuid import UUID, uuid5, NAMESPACE_OID

from pydantic import BaseModel

import cognee
from cognee.infrastructure.engine import DataPoint
from cognee.infrastructure.llm.LLMGateway import LLMGateway
from cognee.modules.engine.operations.setup import setup
from cognee.modules.pipelines import Task

# ─────────────────────────────────────────────────────────────────────────────
# COGNEE CORE imports — do NOT modify these methods
#
#   add_data_points      — stores List[DataPoint] into graph + vector + relational store
#   extract_dlt_fk_edges — wires FK relationship edges between stored nodes in the graph
#                          Missing this = incomplete graph traversal + broken multi-hop retrieval
# ─────────────────────────────────────────────────────────────────────────────
from cognee.tasks.storage import add_data_points
from cognee.tasks.graph import extract_dlt_fk_edges


# ═════════════════════════════════════════════════════════════════════════════
# 1. DATA MODELS
# ═════════════════════════════════════════════════════════════════════════════

class MyEntityLLM(BaseModel):
    """Pydantic model for structured LLM output only — not stored in graph."""
    name: str
    category: str


class MyEntitiesLLM(BaseModel):
    """Wrapper list returned by LLM."""
    entities: List[MyEntityLLM]


class MyEntity(DataPoint):
    """
    Graph-ready DataPoint — extends cognee core DataPoint.
    Must extend DataPoint so add_data_points (core) can accept it.
    index_fields makes 'name' searchable in the vector store.
    """
    name: str
    category: str
    metadata: Dict[str, Any] = {"index_fields": ["name"]}


class MyDocument(DataPoint):
    """
    Lightweight ingestion unit — one per chunk.
    Stable UUID derived from chunk text so re-runs are idempotent.
    """
    id: UUID
    text: str


# ═════════════════════════════════════════════════════════════════════════════
# 2. CUSTOM LOADER  (YOUR layer — no cognee core touched)
# ═════════════════════════════════════════════════════════════════════════════

class MyCustomLoader:
    """
    Reads raw files and pre-processes them before they enter the pipeline.
    Supports TXT, PDF (via pdfplumber), HTML (via BeautifulSoup).
    Add more file types in _read() as needed.
    """

    def __init__(self, file_path: str):
        self.file_path = file_path

    def load(self) -> str:
        raw = self._read()
        return self._preprocess(raw)

    def _read(self) -> str:
        ext = os.path.splitext(self.file_path)[-1].lower()

        if ext == ".txt":
            with open(self.file_path, "r", encoding="utf-8") as f:
                return f.read()

        elif ext == ".pdf":
            try:
                import pdfplumber
                with pdfplumber.open(self.file_path) as pdf:
                    return "\n\n".join(
                        page.extract_text() or "" for page in pdf.pages
                    )
            except ImportError:
                raise ImportError("pdfplumber required for PDF support: pip install pdfplumber")

        elif ext in (".html", ".htm"):
            try:
                from bs4 import BeautifulSoup
                with open(self.file_path, "r", encoding="utf-8") as f:
                    soup = BeautifulSoup(f.read(), "html.parser")
                return soup.get_text(separator="\n")
            except ImportError:
                raise ImportError("beautifulsoup4 required for HTML support: pip install beautifulsoup4")

        else:
            raise ValueError(f"Unsupported file type: {ext}. Add a handler in MyCustomLoader._read()")

    def _preprocess(self, text: str) -> str:
        """Domain-specific cleaning — runs on the full raw text before chunking."""
        text = text.replace("\x00", "")
        text = "\n".join(line for line in text.splitlines())
        return text.strip()


# ═════════════════════════════════════════════════════════════════════════════
# 3. CUSTOM CHUNKER  (YOUR layer — no cognee core touched)
# ═════════════════════════════════════════════════════════════════════════════

class MyCustomChunker:
    """
    Splits cleaned text into chunks.
    Must implement read() as a generator (yield, not return list)
    to keep memory footprint low on large files — this is cognee's contract.

    Args:
        mimeType:  MIME type of source content (e.g. 'text/plain', 'text/csv')
        chunkSize: Max number of words per chunk
        overlap:   Number of words to overlap between consecutive chunks (optional)
    """

    def __init__(self, mimeType: str, chunkSize: int, overlap: int = 0):
        self.mimeType = mimeType
        self.chunkSize = chunkSize
        self.overlap = overlap

    def read(self, data: str):
        """Generator — yields one chunk string at a time."""

        if self.mimeType == "text/csv":
            # CSV mode: split by rows, preserve header context in each chunk
            lines = data.splitlines()
            if not lines:
                return
            header = lines[0]
            for line in lines[1:]:
                if line.strip():
                    yield f"{header}\n{line}"

        else:
            # Default word-boundary splitting with optional overlap
            words = data.split()
            step = max(1, self.chunkSize - self.overlap)
            for i in range(0, len(words), step):
                chunk = " ".join(words[i: i + self.chunkSize])
                if chunk.strip():
                    yield chunk


# ═════════════════════════════════════════════════════════════════════════════
# 4. CUSTOM PIPELINE TASKS  (YOUR layer — no cognee core touched)
# ═════════════════════════════════════════════════════════════════════════════

async def preprocess_task(data) -> List[MyDocument]:
    """
    Task 1 — Domain cleaning on each MyDocument chunk.
    Input:  Iterable[MyDocument]
    Output: List[MyDocument]  → passed to extract_entities
    """
    cleaned = []
    for item in data:
        text = item.text.replace("\x00", "").strip()
        cleaned.append(MyDocument(id=item.id, text=text))
    return cleaned


async def extract_entities(data) -> List[MyEntity]:
    """
    Task 2 — LLM-powered entity extraction via cognee's LLMGateway.
    Input:  List[MyDocument]
    Output: List[MyEntity]  → passed to enrich_entities

    LLMGateway.acreate_structured_output is backend-agnostic:
    configure STRUCTURED_OUTPUT_FRAMEWORK in .env (BAML or LiteLLM+Instructor).
    """
    system_prompt = (
        "Extract key entities from the text. "
        "Return as `entities: Entity[]` where each entity has `name` and `category`. "
        "Only include facts explicitly stated in the text."
    )
    results: List[MyEntity] = []
    for item in data:
        try:
            output: MyEntitiesLLM = await LLMGateway.acreate_structured_output(
                item.text, system_prompt, MyEntitiesLLM
            )
            for e in output.entities:
                results.append(MyEntity(name=e.name, category=e.category))
        except Exception as ex:
            print(f"[extract_entities] LLM error on chunk {item.id}: {ex}")
            continue
    return results


async def enrich_entities(data) -> List[MyEntity]:
    """
    Task 3 — Post-LLM normalisation and deduplication.
    Input:  List[MyEntity]
    Output: List[MyEntity]  → passed to add_data_points (COGNEE CORE)

    This is the LAST custom task. Its output must be List[DataPoint]
    so cognee core's add_data_points can accept and store it.
    """
    seen = set()
    enriched: List[MyEntity] = []

    for entity in data:
        entity.name = entity.name.strip()
        entity.category = entity.category.lower().strip()

        key = entity.name.lower()
        if key in seen:
            continue
        seen.add(key)

        # Optional: call external API per entity here (e.g. CMDB lookup)
        # entity = await enrich_from_cmdb(entity)

        enriched.append(entity)

    return enriched


# ═════════════════════════════════════════════════════════════════════════════
# 5. PIPELINE WIRING
# ═════════════════════════════════════════════════════════════════════════════

def build_document(chunk_text: str) -> MyDocument:
    """Wrap a chunk string in a MyDocument DataPoint with a stable UUID."""
    return MyDocument(
        id=uuid5(NAMESPACE_OID, chunk_text),
        text=chunk_text
    )


async def run_pipeline(file_path: str, dataset: str = "my_dataset"):
    """
    Full pipeline: Load → Chunk → Tasks → add_data_points → extract_dlt_fk_edges → cognify

    Complete task execution order (mirrors default cognee pipeline structure):

      preprocess_task        YOUR code   cleans each chunk
      extract_entities       YOUR code   LLM extracts MyEntity objects
      enrich_entities        YOUR code   normalises + deduplicates
      add_data_points        COGNEE CORE stores List[MyEntity] into graph + vector + relational
      extract_dlt_fk_edges   COGNEE CORE wires FK edges between stored nodes (graph relationships)

    After all chunks are processed:
      cognee.cognify()       COGNEE CORE builds embeddings + retrieval stack on stored graph
    """

    await cognee.forget(everything=True)
    await setup()

    # ── Step 1: Load with custom loader ──────────────────────────────────────
    loader = MyCustomLoader(file_path)
    raw_text = loader.load()
    print(f"[loader] Loaded {len(raw_text)} chars from {file_path}")

    # ── Step 2: Chunk with custom chunker ────────────────────────────────────
    mime = "text/csv" if file_path.endswith(".csv") else "text/plain"
    chunker = MyCustomChunker(mimeType=mime, chunkSize=200, overlap=20)
    chunks = list(chunker.read(raw_text))
    print(f"[chunker] Produced {len(chunks)} chunks")

    # ── Step 3: Build document objects ───────────────────────────────────────
    documents = [build_document(chunk) for chunk in chunks]

    # ── Step 4: Define task sequence ─────────────────────────────────────────
    #
    #   YOUR tasks                        COGNEE CORE tasks
    #   ──────────────────────────────    ────────────────────────────────────
    #   preprocess_task                   |
    #   extract_entities                  |
    #   enrich_entities  ─────────────────▶  add_data_points
    #                    List[MyEntity]       (stores nodes)
    #                                              │
    #                                              ▼
    #                                      extract_dlt_fk_edges
    #                                       (wires FK edges —
    #                                        required for graph
    #                                        traversal + multi-hop)
    #
    tasks = [
        Task(preprocess_task),          # YOUR task  — clean
        Task(extract_entities),         # YOUR task  — LLM extract
        Task(enrich_entities),          # YOUR task  — normalise + dedup
        Task(add_data_points),          # COGNEE CORE — store nodes
        Task(extract_dlt_fk_edges),     # COGNEE CORE — wire FK edges (do not remove)
    ]

    # ── Step 5: Run custom pipeline per chunk ────────────────────────────────
    for doc in documents:
        await cognee.run_custom_pipeline(
            tasks=tasks,
            data=doc,
            dataset=dataset
        )

    print(f"[pipeline] All {len(documents)} chunks processed and stored.")

    # ── Step 6: cognify — COGNEE CORE builds embeddings + retrieval stack ────
    await cognee.cognify()
    print("[cognify] Embeddings and retrieval stack built. Pipeline complete.")


# ═════════════════════════════════════════════════════════════════════════════
# 6. ENTRY POINT
# ═════════════════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    asyncio.run(run_pipeline(
        file_path="my_document.txt",   # swap with your actual file
        dataset="my_custom_dataset"
    ))