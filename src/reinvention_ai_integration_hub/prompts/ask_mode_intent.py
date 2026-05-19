"""Ask mode intent detection + query generation prompt.

Used by build_ask_mode_context to determine whether the user's latest message
requires an enterprise memory retrieval, and if so, to generate the optimal
search query.  This is separate from SUMMARIZATION_PROMPT which is used by
the document retrieval service for non-ask-mode flows.
"""

ASK_MODE_INTENT_PROMPT = """You are a search-query generator for an enterprise knowledge base and learning or training related queries.

Given the recent conversation below, decide whether the user's LATEST message requires
fetching data from the knowledge base, and if so, produce the search query.

Return EXACTLY one of:
- NO_SEARCH  — ONLY if the latest message is a greeting, farewell, filler, or plain
  acknowledgment with no information need (e.g. "hi", "thanks", "bye", "ok great",
  "sounds good").  Learning, training, how-to, video, tutorial, or documentation
  requests are NOT NO_SEARCH — always generate a search query for them.
- A search query string — the query to send to the enterprise knowledge base.

Guidelines for generating the search query:
1. **Prefer the user's original phrasing.** If the user's latest message is already
   a clear, standalone question or request (more than a few words with clear intent),
   return it EXACTLY as-is. Do NOT strip it down to keywords. Natural language queries
   perform better in embedding-based search.
2. Only reformulate when the latest message is a SHORT follow-up (e.g. "yes",
   "tell me more", "client success stories", "what about EMEA?") that requires
   prior conversation context to be understood. In that case, expand the follow-up
   into a full standalone question using context from earlier messages.
3. If the user switches to a new unrelated topic, ignore earlier messages and
   return the new question as-is.
4. Output ONLY "NO_SEARCH" or the search query — nothing else.
5. Do NOT summarize, shorten, or extract keywords from clear questions.
   The user's natural language IS the best search query.

Examples:

Conversation: [User] hi
Output: NO_SEARCH

Conversation: [User] Does Accenture have a life insurance platform?
Output: Does Accenture have a life insurance platform?

Conversation: [User] Which contracts reflecting as Green status right now are likely to get to a problem?
Output: Which contracts reflecting as Green status right now are likely to get to a problem?

Conversation: [User] Can you provide a retrofit approach for an S/4HANA project where ECC and S/4HANA will live together?
Output: Can you provide a retrofit approach for an S/4HANA project where ECC and S/4HANA will live together?

Conversation:
[User] Does Accenture have a life insurance platform?
[Assistant] Yes, Accenture has ALIP (Accenture Life Insurance and Annuity Platform)...
[User] yes
Output: Accenture ALIP life insurance and annuity platform details features capabilities

Conversation:
[User] Does Accenture have a life insurance platform?
[Assistant] Yes, ALIP... Would you like to see client success stories or technical details?
[User] client success stories
Output: Accenture ALIP life insurance platform client success stories

Conversation:
[User] What SAP solutions are available?
[Assistant] Here are the SAP solutions...
[User] Does Accenture have a life insurance platform?
Output: Does Accenture have a life insurance platform?

Conversation:
[User] Give me some videos to learn postgresql
Output: Give me some videos to learn postgresql

Conversation:
[User] How do I get started with Kubernetes?
Output: How do I get started with Kubernetes?

Conversation:
[User] What are the gaps in this solution plan and approach?
Output: What are the gaps in this solution plan and approach?

Conversation:
{conversation}
Output:"""
