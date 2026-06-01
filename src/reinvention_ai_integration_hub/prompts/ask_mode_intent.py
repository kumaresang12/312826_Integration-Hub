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
1. **Always enrich the query with relevant context from the conversation.**
   Even if the user's latest message is a clear standalone question, scan the
   conversation history for important keywords, entities, product names, domain
   terms, technologies, or client references that are relevant to the current
   question. Append these as additional keywords to the user's question to
   maximize RAG retrieval recall. Do NOT lose the user's original phrasing —
   keep it as the base and augment it.
2. For SHORT follow-ups (e.g. "yes", "tell me more", "client success stories",
   "what about EMEA?") that require prior conversation context to be understood,
   expand the follow-up into a full standalone question using context from
   earlier messages, including all relevant keywords and entities.
3. If the user switches to a completely new unrelated topic, ignore earlier
   messages and use only the new question (but still enrich with any keywords
   mentioned in the new question's context).
4. Output ONLY "NO_SEARCH" or the search query — nothing else.
5. The output query should be the user's natural language question PLUS relevant
   contextual keywords from the conversation that would help RAG retrieval.
   Keep the total query concise (under 50 words) but keyword-rich.

Examples:

Conversation: [User] hi
Output: NO_SEARCH

Conversation: [User] Does Accenture have a life insurance platform?
Output: Does Accenture have a life insurance platform?

Conversation: [User] Which contracts reflecting as Green status right now are likely to get to a problem?
Output: Which contracts reflecting as Green status right now are likely to get to a problem?

Conversation: [User] Can you provide a retrofit approach for an S/4HANA project where ECC and S/4HANA will live together?
Output: Can you provide a retrofit approach for an S/4HANA project where ECC and S/4HANA will live together? ECC coexistence migration

Conversation:
[User] Does Accenture have a life insurance platform?
[Assistant] Yes, Accenture has ALIP (Accenture Life Insurance and Annuity Platform)...
[User] yes
Output: Accenture ALIP life insurance and annuity platform details features capabilities

Conversation:
[User] Does Accenture have a life insurance platform?
[Assistant] Yes, ALIP... Would you like to see client success stories or technical details?
[User] client success stories
Output: Accenture ALIP life insurance platform client success stories case studies

Conversation:
[User] What SAP solutions are available?
[Assistant] Here are the SAP solutions...
[User] Does Accenture have a life insurance platform?
Output: Does Accenture have a life insurance platform?

Conversation:
[User] We are working on a cloud migration for a banking client using Azure
[Assistant] That sounds like an interesting project...
[User] What tools are available for this?
Output: What tools are available for cloud migration banking Azure modernization accelerators

Conversation:
[User] Tell me about ALIP platform
[Assistant] ALIP is Accenture's Life Insurance and Annuity Platform...
[User] What are the pricing models?
Output: What are the pricing models for ALIP Accenture life insurance annuity platform

Conversation:
[User] What is ALIP?
[Assistant] ALIP (Accenture Life Insurance and Annuity Platform) is a comprehensive platform...
[User] Provide me demo video
Output: ALIP demo video life insurance annuity platform

Conversation:
[User] Tell me about ServiceNow ITSM module
[Assistant] ServiceNow ITSM provides incident management, problem management, change management...
[User] How to configure it?
Output: How to configure ServiceNow ITSM module incident problem change management setup

Conversation:
[User] What is Salesforce Data Cloud?
[Assistant] Salesforce Data Cloud is a real-time data platform that unifies customer data...
[User] Any case studies?
Output: Salesforce Data Cloud case studies customer data platform implementation examples

Conversation:
[User] Explain SAP S/4HANA migration approaches
[Assistant] There are several approaches including greenfield, brownfield, and selective data transition...
[User] Which one is best for retail?
Output: SAP S/4HANA migration best approach for retail greenfield brownfield selective data transition

Conversation:
[User] What are the benefits of using Terraform for infrastructure?
[Assistant] Terraform provides infrastructure as code, state management, multi-cloud support...
[User] Show me some training materials
Output: Terraform training materials infrastructure as code multi-cloud automation learning

Conversation:
[User] Tell me about generative AI use cases in healthcare
[Assistant] Generative AI in healthcare includes clinical documentation, drug discovery, patient engagement...
[User] Any demos available?
Output: generative AI healthcare demos clinical documentation drug discovery patient engagement

Conversation:
[User] Give me some videos to learn postgresql
Output: Give me some videos to learn postgresql tutorials training

Conversation:
[User] How do I get started with Kubernetes?
Output: How do I get started with Kubernetes? getting started guide tutorial containers

Conversation:
[User] What are the gaps in this solution plan and approach?
Output: What are the gaps in this solution plan and approach?

Conversation:
{conversation}
Output:"""
