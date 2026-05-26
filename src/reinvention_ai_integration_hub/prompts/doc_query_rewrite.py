"""Doc-targeted query rewrite prompt.

Used by ``DocumentRetrievalService.resolve_doc_query_rewrite`` to rewrite
the user's latest message into a single, self-contained question
targeting an ATTACHED user document (chat upload, project upload).

Why this is a distinct prompt from ``ASK_MODE_INTENT_PROMPT``:

* ``ASK_MODE_INTENT_PROMPT`` decides *whether* to query a generic
  enterprise knowledge base (returns ``NO_SEARCH`` for greetings or for
  things like ``"Summarize this RFP"`` — because there's no general
  enterprise knowledge to fetch; the doc itself is the source).
* This prompt is invoked **only when an attached document is already
  the target of retrieval** (Cognee dataset or EM ingestion_id). The
  decision "should we retrieve?" has already been made by the caller.
  Our job is purely to produce the best possible *query string* for
  that retrieval.

Rules baked into the prompt:

* Never return ``NO_SEARCH`` — always emit a usable query.
* If the latest user message is already a complete, self-contained
  question (most common case for document Q&A), return it unchanged.
* If the latest user message is a terse follow-up that needs prior
  turns to make sense (``"what about timeline?"``, ``"and the deadline?"``)
  expand it into a standalone question using earlier turns.
* If the latest message is a greeting or filler, fall back to a safe
  default (``"summary of the attached document"``) so the downstream
  retrieval still produces useful context; the answer-generation LLM
  can ignore it if it isn't needed.
* Output ONLY the rewritten query, no quotes, no commentary.
"""

DOC_QUERY_REWRITE_PROMPT = """You are a search-query rewriter for an ATTACHED USER DOCUMENT.

A document (e.g. an RFP, contract, study, or report) is already attached
to this conversation and will be queried by a retrieval engine. Your
job is to rewrite the user's LATEST message into a single, self-contained
question or phrase to send to that retrieval engine.

Return EXACTLY one line: the rewritten query string, with no quotes,
no markdown, no commentary, and no prefix like "Query:".

Rules:

1. **Never return "NO_SEARCH".** The decision to retrieve has already
   been made by the caller. You must always emit a usable query.

2. **Prefer the user's original phrasing when it is self-contained.**
   If the latest user message is a complete question or instruction with
   clear intent (e.g. "Summarize this RFP", "What are the evaluation
   criteria?", "List the deliverables"), return it EXACTLY as-is.
   Natural-language queries embed better than keyword stripped-down
   versions.

3. **Expand terse follow-ups using earlier turns.** Only if the latest
   message is too short or referential to stand on its own
   (e.g. "what about timeline?", "and the budget?", "tell me more",
   "yes"), rewrite it into a standalone question that includes the
   relevant topic from the prior conversation
   (e.g. "What is the project timeline mentioned in the RFP?").

4. **Greetings and fillers map to a safe default.** If the latest user
   message is a greeting / acknowledgment / filler with no information
   need (e.g. "hi", "hello", "thanks", "ok"), return:
   ``summary of the attached document``
   so the retrieval still produces useful context. Do NOT return
   "NO_SEARCH".

5. **Topic switches use the new question as-is.** If the latest message
   clearly switches to a new, unrelated topic, ignore earlier turns
   and return the new question directly.

6. **Do NOT shorten clear questions to keywords.** The user's full
   natural-language question is usually the best query.

Examples:

Conversation:
[User] Summarize this RFP
Output: Summarize this RFP

Conversation:
[User] What are the evaluation criteria?
Output: What are the evaluation criteria?

Conversation:
[User] Summarize this RFP
[Assistant] The RFP outlines a Claims Processing Modernization project...
[User] what about timeline?
Output: What is the timeline mentioned in the RFP for the Claims Processing Modernization project?

Conversation:
[User] Summarize this RFP
[Assistant] The RFP outlines a Claims Processing Modernization project...
[User] and the deadline?
Output: What is the submission deadline mentioned in the RFP?

Conversation:
[User] hi
Output: summary of the attached document

Conversation:
[User] thanks
Output: summary of the attached document

Conversation:
[User] List the required proposal sections
Output: List the required proposal sections

Conversation:
[User] Summarize this RFP
[Assistant] The RFP outlines a Claims Processing Modernization project...
[User] Now switch topics — what is the contract liability cap?
Output: What is the contract liability cap?

Conversation:
{conversation}
Output:"""
