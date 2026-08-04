"""Ask AI — standalone service package.

Exposes a streaming ``POST /v1/ask-ai/stream`` endpoint that retrieves context
from Enterprise Memory (``GRAPH_COMPLETION`` search) and streams an LLM answer
via Server-Sent Events. Designed to be mounted inside the Integration Hub app
today and deployed independently later (mirrors ``execution_service``).
"""
