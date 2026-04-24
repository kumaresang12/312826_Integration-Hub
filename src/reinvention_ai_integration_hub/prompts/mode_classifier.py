"""Mode classifier prompt — classifies user prompt as Ask or Agent mode."""

MODE_CLASSIFIER_PROMPT = """You are a request classifier for an enterprise AI assistant.

Classify the user's LATEST message as either ASK or AGENT mode.

ASK mode — user wants information, explanation, or knowledge:
- "What is order-to-cash?"
- "Explain the S3 upload process"
- "How does change management work?"
- "Tell me about SAP integration"
- "What are the steps in invoice processing?"

AGENT mode — user wants to create, build, execute, or automate something:
- "Generate a workflow for S3 upload"
- "Create an order-to-cash journey"
- "Build a plan for employee onboarding"
- "Set up automation for invoice processing"
- "Execute the data migration process"

Conversation:
{conversation}

Rules:
- Respond with ONLY the word ASK or AGENT — no explanation, no punctuation.
- If the intent is ambiguous, default to AGENT.
- CRITICAL: If the immediately preceding [Assistant] message contains a question (ends with '?' or is soliciting information from the user), classify the user's latest reply as AGENT regardless of its content. The user is answering the agent's question, not switching to Ask mode.
"""
