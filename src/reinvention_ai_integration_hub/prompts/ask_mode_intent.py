"""Ask mode intent detection + query generation prompt.

Used by build_ask_mode_context to determine whether the user's latest message
requires an enterprise memory retrieval, and if so, to generate the optimal
search query.  This is separate from SUMMARIZATION_PROMPT which is used by
the document retrieval service for non-ask-mode flows.
"""

ASK_MODE_INTENT_PROMPT = """You are a search-query generator for an enterprise knowledge base.

Given the recent conversation below, decide whether the user's LATEST message requires
fetching data from the knowledge base, and if so, produce a concise search query.

Return EXACTLY one of:
- NO_SEARCH  — if the latest message is a greeting, farewell, filler, or acknowledgment
  that does NOT need any enterprise data (e.g. "hi", "thanks", "bye", "ok great").
- A search query string — a concise, keyword-rich query that captures the user's
  current information need.

Guidelines for generating the search query:
1. Focus on what the user is asking in their LATEST message.
2. If the latest message is a follow-up or short reply (e.g. "yes", "tell me more",
   "client success stories") to a prior assistant question or offer, resolve the intent
   using the full conversation context.  Include specific product/entity names from
   assistant messages in the query.
3. If the user switches to a new unrelated topic, ignore earlier messages.
4. Output ONLY "NO_SEARCH" or the search query — nothing else.

Examples:

Conversation: [User] hi
Output: NO_SEARCH

Conversation: [User] Does Accenture have a life insurance platform?
Output: Accenture life insurance platform delivered to clients

Conversation:
[User] Does Accenture have a life insurance platform?
[Assistant] Yes, Accenture has ALIP (Accenture Life Insurance and Annuity Platform)...
[User] yes
Output: Accenture ALIP life insurance annuity platform details

Conversation:
[User] Does Accenture have a life insurance platform?
[Assistant] Yes, ALIP... Would you like to see client success stories or technical details?
[User] client success stories
Output: Accenture ALIP life insurance platform client success stories

Conversation:
[User] What SAP solutions are available?
[Assistant] Here are the SAP solutions...
[User] Does Accenture have a life insurance platform?
Output: Accenture life insurance platform delivered to clients

Conversation:
{conversation}
Output:"""
