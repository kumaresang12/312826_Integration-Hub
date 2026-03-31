"""
Activity - Unit of work for step execution
This is the seam where Temporal will bolt on later (@activity.defn)
"""

import asyncio
import json
import logging
import re

# Import top-level application models
import sys
import time
from abc import ABC, abstractmethod
from datetime import datetime
from pathlib import Path

import requests

# Import executor domain models
from .models import ExecutionStatus, StepContext, StepResult

src_dir = Path(__file__).parent.parent
if str(src_dir) not in sys.path:
    sys.path.insert(0, str(src_dir))

from core.mcp_connector import MCPConnector
from models.chat_completion import ChatCompletionRequest, ChatMessage
from models.tenant_config import TenantConfig

logger = logging.getLogger(__name__)


class Activity(ABC):
    """
    Abstract base class for activities.
    When migrating to Temporal, add @activity.defn decorator to implementations.
    """

    name: str

    @abstractmethod
    async def execute(self, context: StepContext) -> StepResult:
        """
        Execute the activity with the given context.

        Args:
            context: Step execution context

        Returns:
            StepResult
        """


class ExecuteStepActivity(Activity):
    """
    Activity that executes a single step by calling the resolved agent via MCPConnector.

    This is the core execution unit - it takes a step description and agent,
    constructs a task prompt, invokes the agent, and returns the result.

    When migrating to Temporal: add @activity.defn decorator, logic stays identical.
    """

    name = "execute_step"

    # Field names that are typically used as the main natural-language prompt.
    # If an agent's input_schema contains any of these string fields and no
    # explicit value is available from previous steps or user-collected input,
    # the step description (or the user's free-text input) is used as the value.
    _MESSAGE_LIKE_FIELDS: frozenset[str] = frozenset({
        "message", "query", "prompt", "text", "question",
        "content", "task", "instruction", "request",
    })

    def __init__(self, tenant_config: TenantConfig):
        """
        Initialize the activity.

        Args:
            tenant_config: Tenant configuration for MCP connector
        """
        self.tenant_config = tenant_config

    async def execute(self, context: StepContext) -> StepResult:
        """
        Execute a single step by invoking the resolved agent.

        Flow:
        1. Build task prompt from step name + description
        2. Create MCP connector with tenant config
        3. Call agent via MCPConnector.chat_completion()
        4. Parse response and return StepResult

        Args:
            context: Step execution context with step + agent

        Returns:
            StepResult with success/failure and output
        """
        start_time = time.time()
        started_at = datetime.utcnow()

        step = context.step
        agent = context.agent

        logger.info(
            f"Executing step: {step.step_id} ({step.name}) "
            f"with agent: {agent.agent_id} ({agent.agent_name})"
        )

        try:
            # Check if this agent has a direct API endpoint via runtime config
            logger.info(f"Agent runtime: {agent.runtime}")
            
            api_endpoint = None
            http_method = None
            structured_output = None
            raw_agent_response = None
            if agent.runtime and agent.runtime.get("http_config"):
                http_config = agent.runtime["http_config"]
                api_endpoint = http_config.get("base_url")
                http_method = http_config.get("http_method") or http_config.get("method")  # Support both field names
            
            if api_endpoint and http_method:
                logger.info(f"Calling agent {agent.agent_id} via direct API: {api_endpoint}")
                output = await self._call_agent_api_directly(context)
                model_used = f"direct-api:{api_endpoint}"

                # If output is a JSON object with __structured_output__ key,
                # split into structured_output dict and plain text output.
                raw_agent_response = None
                try:
                    parsed = json.loads(output) if output else None
                    if isinstance(parsed, dict):
                        # Extract the raw agent HTTP response for transparency
                        raw_agent_response = parsed.pop("__raw_agent_response__", None)

                        if "__structured_output__" in parsed:
                            structured_output = parsed["__structured_output__"]
                            # Use the primary text field (assistant_message or first string field) as plain output
                            output = self._pick_primary_text(structured_output)
                        elif raw_agent_response:
                            # No schema extraction — use the raw response as structured output
                            structured_output = raw_agent_response
                            output = self._pick_primary_text(structured_output) if isinstance(structured_output, dict) else json.dumps(structured_output)
                except (json.JSONDecodeError, TypeError):
                    pass
            else:
                # Standard LiteLLM flow
                # Build the task prompt
                prompt = self._build_task_prompt(context)

                # Create MCP connector
                connector = MCPConnector(
                    tenant_config=self.tenant_config,
                    transaction_id=context.execution_id,
                    product_caller="journey_executor",
                )

                # Build chat completion request
                request = self._build_chat_request(prompt, agent)

                # Call the agent
                logger.info(f"Calling agent {agent.agent_id} with model: {request.model}")
                response = await connector.chat_completion(request)

                # Extract output from response
                output = self._extract_output(response)
                model_used = request.model

            duration_ms = int((time.time() - start_time) * 1000)

            # Log output preview for debugging
            output_preview = output[:200] if len(output) > 200 else output
            logger.info(
                f"Step {step.step_id} completed successfully "
                f"in {duration_ms}ms, output length: {len(output)}"
            )
            logger.info(f"Output preview: {output_preview}...")

            # Build metadata — include raw agent response when available
            result_metadata = {
                    "agent_name": agent.agent_name,
                    "agent_provider": agent.provider,
                    "model": model_used,
            }
            if raw_agent_response is not None:
                result_metadata["raw_agent_response"] = raw_agent_response

            return StepResult(
                step_id=step.step_id,
                status=ExecutionStatus.SUCCESS,
                output=output,
                error=None,
                structured_output=structured_output,
                duration_ms=duration_ms,
                agent_used=agent.agent_id,
                metadata=result_metadata,
                started_at=started_at,
                completed_at=datetime.utcnow(),
            )

        except Exception as e:
            duration_ms = int((time.time() - start_time) * 1000)
            error_msg = str(e)

            logger.error(
                f"Step {step.step_id} failed after {duration_ms}ms: {error_msg}", exc_info=True
            )

            return StepResult(
                step_id=step.step_id,
                status=ExecutionStatus.FAILED,
                output=None,
                error=error_msg,
                duration_ms=duration_ms,
                agent_used=agent.agent_id,
                metadata={
                    "agent_name": agent.agent_name,
                    "error_type": type(e).__name__,
                },
                started_at=started_at,
                completed_at=datetime.utcnow(),
            )

    def _build_task_prompt(self, context: StepContext) -> str:
        """
        Build the task prompt for the agent.

        Constructs a focused prompt that tells the agent exactly what to do
        for this specific step.

        Args:
            context: Step execution context

        Returns:
            Task prompt string
        """
        step = context.step

        prompt_parts = [
            f"You are executing Step {step.step_number}: {step.name}",
            "",
        ]

        # Add step description if available
        if step.description:
            prompt_parts.extend(
                [
                    "Step Description:",
                    step.description,
                    "",
                ]
            )

        # Add justification for why this agent was chosen
        if step.justification:
            prompt_parts.extend(
                [
                    "Why you were selected for this step:",
                    step.justification,
                    "",
                ]
            )

        # Add instruction
        prompt_parts.extend(
            [
                "Your task:",
                f"Produce a concrete, actionable deliverable for '{step.name}'. "
                "Be specific, thorough, and professional. Provide a result that can be "
                "used by the next step in the journey or presented to stakeholders.",
                "",
            ]
        )

        # Add context from previous steps if available
        if context.previous_results:
            prompt_parts.extend(
                [
                    "Previous Steps Completed:",
                ]
            )
            for prev_result in context.previous_results[-3:]:  # Last 3 steps
                if prev_result.status == ExecutionStatus.SUCCESS:
                    prompt_parts.append(f"- {prev_result.step_id}: ✓ Completed")
            prompt_parts.append("")

        prompt_parts.extend(
            [
                "Deliver your response as the step output. Be comprehensive and actionable.",
            ]
        )

        return "\n".join(prompt_parts)

    def _build_chat_request(self, prompt: str, agent: "ResolvedAgent") -> ChatCompletionRequest:
        """
        Build ChatCompletionRequest for the agent.

        Args:
            prompt: Task prompt
            agent: Resolved agent configuration

        Returns:
            ChatCompletionRequest
        """
        # Use model from runtime or fallback
        model = agent.runtime.get("model") if agent.runtime else "gpt-4"

        # Extract temperature from agent config if available
        temperature = agent.config.get("temperature", 0.7)
        max_tokens = agent.config.get("max_tokens", 4096)

        messages = [ChatMessage(role="user", content=prompt)]

        return ChatCompletionRequest(
            model=model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            stream=False,  # Non-streaming for activity execution
        )

    def _extract_output(self, response) -> str:
        """
        Extract output text from ChatCompletionResponse.

        Args:
            response: ChatCompletionResponse from MCP connector

        Returns:
            Output string
        """
        if not response.choices:
            return ""

        first_choice = response.choices[0]
        message = first_choice.message

        return message.content or ""

    def _extract_output_using_schema(
        self, result: dict, output_schema: dict, step_id: str
    ) -> str:
        """
        Extract output from agent response using the agent's output_schema.

        Iterates over the keys defined in output_schema and pulls matching
        values from the raw JSON response.  The result is returned as a JSON
        string wrapping a ``__structured_output__`` envelope so the caller can
        split it into ``structured_output`` (dict) and a plain-text ``output``.

        Args:
            result: Raw JSON response dict from the agent API
            output_schema: The ``output_schema`` dict from the agent's runtime config
            step_id: Step ID (for logging)

        Returns:
            JSON string with ``__structured_output__`` key containing all
            extracted fields.
        """
        structured: dict = {}
        for field_name, field_def in output_schema.items():
            if field_name in result:
                structured[field_name] = result[field_name]
            else:
                logger.debug(
                    f"Step {step_id}: output_schema field '{field_name}' "
                    f"not found in agent response"
                )

        # If NO schema fields matched at all, fall back to the entire response
        # so data is never silently lost.
        if not structured:
            logger.warning(
                f"Step {step_id}: no output_schema fields matched agent response. "
                f"Returning full response body."
            )
            structured = result

        logger.info(
            f"Step {step_id}: extracted {len(structured)} fields via output_schema "
            f"({list(structured.keys())})"
        )

        return json.dumps({"__structured_output__": structured})

    @staticmethod
    def _pick_primary_text(structured_output: dict) -> str:
        """
        Choose a human-readable plain-text representation from the structured
        output, used as the ``output`` string in ``StepResult``.

        Priority order:
        1. ``assistant_message`` (common convention)
        2. ``md_content`` / ``html_content`` (legacy agents)
        3. First string-valued field in the dict
        4. JSON dump of the whole dict as a last resort

        Args:
            structured_output: Dict of schema-extracted fields

        Returns:
            Plain-text output string
        """
        for preferred_key in ("assistant_message", "md_content", "html_content", "message", "content", "response", "text", "answer"):
            if preferred_key in structured_output and isinstance(
                structured_output[preferred_key], str
            ):
                return structured_output[preferred_key]

        # Fall back to the first string field
        for value in structured_output.values():
            if isinstance(value, str) and value:
                return value

        # Last resort — serialise the whole thing
        return json.dumps(structured_output)

    def _extract_step_number(self, step_number_str: str) -> int:
        """
        Extract numeric step number from step_number field.

        Args:
            step_number_str: Step number string (e.g., "Step: 1")

        Returns:
            Integer step number
        """
        # Extract number from formats like "Step: 1" or "1"
        match = re.search(r"\d+", step_number_str)
        if match:
            return int(match.group())
        return 1  # Default fallback

    def _prepare_request_body(
        self,
        agent,
        step,
        content_type: str,
        previous_results: list | None = None,
        attached_files: list[dict] | None = None,
    ):
        """
        Build a request payload that is strictly driven by the agent's input_schema.

        Value-resolution priority (lowest → highest; higher sources override lower):
          1. Previous dependency-step outputs — structured_output or
             raw_agent_response (newest dep first so the most-recent value wins
             when multiple deps export the same field name).
          2. Step-level context (execution_id exposed as conversation_id).
          3. User-collected input:
               • Free-text keys (user_response / input / user_input) are captured
                 as `user_message` and are NOT injected into candidates directly.
               • Named fields that match input_schema → override candidate slot.
               • Unknown keys → added as-is for backward compatibility.

        Payload construction:
          • If input_schema is defined: iterate its fields and assign values using
            the rules above.  Message-like string fields (message, query, prompt …)
            fall back to user_message → step.description when no candidate exists.
            Required fields with no value produce a warning and are omitted.
            Optional fields with no value are silently omitted.
          • If input_schema is absent/empty: legacy fallback — {'message': …} plus
            any named user-input fields.

        Args:
            agent: ResolvedAgent with configuration
            step: NormalizedStep with step details
            content_type: Content-Type header from http_config
            previous_results: Serialised StepResult objects from dependency steps

        Returns:
            Tuple of (data, files) ready for the requests library
        """
        # ── Resolve input_schema ─────────────────────────────────────────────
        input_schema: dict = {}
        if agent.runtime:
            input_schema = agent.runtime.get("input_schema") or {}

        # ── Build candidate value pool ───────────────────────────────────────
        candidates: dict = {}

        # 1. Previous step outputs (newest first — most-recent value wins for
        #    named fields in input_schema, e.g. conversation_id)
        if previous_results:
            for prev in reversed(previous_results):
                structured: dict = {}
                if hasattr(prev, "structured_output"):
                    structured = prev.structured_output or {}
                    if not structured and hasattr(prev, "metadata"):
                        structured = (prev.metadata or {}).get("raw_agent_response") or {}
                elif isinstance(prev, dict):
                    structured = prev.get("structured_output") or {}
                    if not structured:
                        structured = (prev.get("metadata") or {}).get("raw_agent_response") or {}
                for k, v in structured.items():
                    if k not in candidates:
                        candidates[k] = v
                        logger.debug(f"Candidate from prev step: '{k}'")

        # 2. Step-level context
        if hasattr(step, "execution_id") and step.execution_id:
            candidates.setdefault("conversation_id", step.execution_id)
            candidates.setdefault("execution_id", step.execution_id)

        # 3. User-collected input (highest priority)
        free_text_keys: set[str] = {"user_response", "input", "user_input"}
        user_message: str | None = None

        if step.collected_user_input:
            for key, value in step.collected_user_input.items():
                if key in free_text_keys and isinstance(value, str) and value.strip():
                    user_message = value.strip()
                    logger.info(f"User free-text captured: key='{key}' ({len(user_message)} chars)")
                else:
                    # Named field — override any prev-step value
                    candidates[key] = value
                    logger.info(f"User input field '{key}' added (value={repr(value)[:60]})")

        # ── Build final payload ──────────────────────────────────────────────
        if not input_schema:
            # Legacy fallback: no schema defined
            logger.info("No input_schema defined — using legacy message-only payload")
            payload: dict = {
                "message": user_message if user_message is not None else (step.description or "")
            }
            if step.collected_user_input:
                for k, v in step.collected_user_input.items():
                    if k not in free_text_keys:
                        payload[k] = v
            logger.info(f"Legacy payload keys: {list(payload.keys())}")
            return self._encode_payload(payload, content_type, agent)

        payload = {}
        for field_name, field_def in input_schema.items():
            field_info = field_def if isinstance(field_def, dict) else {}
            field_type = field_info.get("type", "string")
            is_required = bool(field_info.get("required", False))

            if field_name in candidates:
                payload[field_name] = candidates[field_name]
                logger.info(f"Schema field '{field_name}' ← candidate pool")

            elif field_type == "array" and field_name == "attached_files":
                if attached_files:
                    payload[field_name] = attached_files
                    logger.info(
                        f"Schema field 'attached_files' ← {len(attached_files)} attached file(s) from request"
                    )
                elif is_required:
                    logger.warning(
                        "Required schema field 'attached_files' has no data — omitted"
                    )
                else:
                    logger.debug("Optional schema field 'attached_files' has no value — omitted")

            elif (
                field_type == "string"
                and field_name.lower() in self._MESSAGE_LIKE_FIELDS
            ):
                # Primary prompt field: user free-text input or step description.
                # Previous assistant output is intentionally NOT appended here —
                # context continuity is handled by conversation_id on the agent side.
                value = user_message if user_message is not None else (step.description or "")
                payload[field_name] = value
                source = "user free-text" if user_message is not None else "step description"
                logger.info(f"Schema field '{field_name}' ← {source}")

            elif is_required:
                logger.warning(
                    f"Required schema field '{field_name}' (type={field_type}) has no "
                    "value from prev steps, user input, or step description — omitted"
                )
            else:
                logger.debug(f"Optional schema field '{field_name}' has no value — omitted")

        logger.info(f"Schema-driven payload keys: {list(payload.keys())}")
        return self._encode_payload(payload, content_type, agent)

    def _encode_payload(
        self,
        base_data: dict,
        content_type: str,
        agent=None,
    ):
        """
        Encode a prepared payload dict for the target Content-Type.

        Returns:
            (data, files) tuple for the requests library
        """
        content_type_normalized = content_type.lower().split(";")[0].strip()
        logger.info(f"Encoding payload for Content-Type: {content_type_normalized}")

        if content_type_normalized == "application/json":
            return base_data, None

        if content_type_normalized == "multipart/form-data":
            # Only scalar values can be sent as form fields; lists/dicts are JSON-encoded
            form_data = {
                k: json.dumps(v) if isinstance(v, (list, dict)) else v
                for k, v in base_data.items()
                if not isinstance(v, bytes)
            }
            files: dict = {}
            if agent and hasattr(agent, "config") and agent.config.get("file_fields"):
                for field_name, file_info in agent.config["file_fields"].items():
                    files[field_name] = (
                        file_info.get("filename", "file.txt"),
                        file_info.get("content", ""),
                        file_info.get("content_type", "text/plain"),
                    )
            return form_data, files if files else None

        if content_type_normalized == "application/x-www-form-urlencoded":
            return base_data, None

        # Fallback to JSON for unknown content types
        logger.warning(f"Unknown Content-Type: {content_type_normalized}, defaulting to JSON")
        return base_data, None

    async def _call_agent_api_directly(self, context: StepContext) -> str:
        """
        Call agent via direct HTTP API instead of LiteLLM proxy.
        Uses runtime.http_config for endpoint and configuration.

        Args:
            context: Step execution context

        Returns:
            HTML content output from agent

        Raises:
            Exception: If API call fails or returns error
        """
        agent = context.agent
        step = context.step

        # Extract HTTP config from runtime
        if not agent.runtime or not agent.runtime.get("http_config"):
            raise ValueError(f"Agent {agent.agent_id} has no runtime HTTP configuration")
        
        http_config = agent.runtime["http_config"]
        base_url = http_config.get("base_url")
        endpoints = http_config.get("endpoints", {})
        execute_path = endpoints.get("execute", {}).get("path", "/api/query")
        http_method = http_config.get("http_method", "POST")
        headers = http_config.get("headers", {})
        timeout = http_config.get("timeout", 300)
        
        # Build full URL
        api_url = f"{base_url}{execute_path}"
        
        logger.info(f"Direct API call to {api_url}")
        logger.info(f"HTTP Method: {http_method}")

        # Get Content-Type from headers (default to application/json)
        content_type = headers.get("Content-Type", "application/json")

        # Prepare request body based on Content-Type
        payload_data, files = self._prepare_request_body(
            agent,
            step,
            content_type,
            previous_results=[
                r if not hasattr(r, "model_dump") else r
                for r in context.previous_results
            ] if context.previous_results else [],
            attached_files=context.metadata.get("attached_files") if context.metadata else None,
        )

        logger.info(f"Payload: {payload_data}")
        if files:
            logger.info(f"Files: {list(files.keys())}")

        # Make HTTP request using asyncio
        loop = asyncio.get_event_loop()

        # Prepare the request based on content type
        content_type_normalized = content_type.lower().split(";")[0].strip()

        # Build request kwargs dynamically based on content type
        request_kwargs = {
            "url": api_url,
            "timeout": timeout,
        }

        if content_type_normalized == "multipart/form-data":
            # For multipart/form-data, remove Content-Type from headers
            # requests library will set it automatically with the proper boundary.
            # IMPORTANT: pass fields via files= as (None, value) tuples — this forces
            # true multipart encoding. Using data= alone sends application/x-www-form-urlencoded.
            multipart_fields = {k: (None, str(v)) for k, v in payload_data.items()}
            if files:
                multipart_fields.update(files)
            request_kwargs["files"] = multipart_fields
            request_kwargs["headers"] = {
                k: v for k, v in headers.items() if k.lower() != "content-type"
            }

        elif content_type_normalized == "application/x-www-form-urlencoded":
            # For form-urlencoded, use data parameter
            request_kwargs["data"] = payload_data
            request_kwargs["headers"] = headers

        else:
            # For JSON (default), use json parameter
            request_kwargs["json"] = payload_data
            request_kwargs["headers"] = headers

        # Execute single HTTP POST request
        response = await loop.run_in_executor(None, lambda: requests.post(**request_kwargs))

        # Check response status
        if response.status_code == 422:
            error_detail = response.json().get("detail", "Validation error")
            logger.error(f"Agent API validation error: {error_detail}")
            raise Exception(f"Agent API validation error: {error_detail}")

        response.raise_for_status()

        # Parse response — keep the raw body for transparency
        result = response.json()

        logger.info(f"Agent API success for step: {step.step_id}")
        logger.info(f"Raw agent response keys: {list(result.keys()) if isinstance(result, dict) else type(result)}")

        # Always wrap the raw agent response so it can be surfaced to the client.
        # We embed __raw_agent_response__ alongside __structured_output__ when schema
        # extraction is used.  The caller (execute()) pulls it out.
        raw_response = result

        # Extract output using the agent's output_schema if available
        output_schema = None
        if agent.runtime and agent.runtime.get("output_schema"):
            output_schema = agent.runtime["output_schema"]

        if output_schema:
            structured_json = self._extract_output_using_schema(result, output_schema, step.step_id)
            # Inject raw response alongside structured output
            try:
                envelope = json.loads(structured_json)
                envelope["__raw_agent_response__"] = raw_response
                return json.dumps(envelope)
            except (json.JSONDecodeError, TypeError):
                return structured_json

        # Fallback: legacy hardcoded extraction for html_content / md_content
        html_content = result.get("html_content", "") if isinstance(result, dict) else ""
        md_content = result.get("md_content", "") if isinstance(result, dict) else ""

        logger.info(
            f"Response contains - HTML: {len(html_content)} chars, MD: {len(md_content)} chars"
        )

        if html_content and md_content:
            output = json.dumps({"html_content": html_content, "md_content": md_content})
            logger.info(f"Returning combined output with both formats ({len(output)} chars)")
            return output
        if html_content:
            logger.info(f"Returning HTML content only ({len(html_content)} chars)")
            return html_content
        if md_content:
            logger.info(f"Returning MD content only ({len(md_content)} chars)")
            return md_content

        # No legacy fields matched — return the entire raw response so data is never lost
        logger.info(
            f"No legacy fields (html_content/md_content) found. "
            f"Returning full agent response body as JSON."
        )
        return json.dumps({"__raw_agent_response__": raw_response})
