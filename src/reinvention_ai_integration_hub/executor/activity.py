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
            if agent.runtime and agent.runtime.get("http_config"):
                http_config = agent.runtime["http_config"]
                api_endpoint = http_config.get("base_url")
                http_method = http_config.get("http_method") or http_config.get("method")  # Support both field names
            
            if api_endpoint and http_method:
                logger.info(f"Calling agent {agent.agent_id} via direct API: {api_endpoint}")
                output = await self._call_agent_api_directly(context)
                model_used = f"direct-api:{api_endpoint}"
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

            return StepResult(
                step_id=step.step_id,
                status=ExecutionStatus.SUCCESS,
                output=output,
                error=None,
                duration_ms=duration_ms,
                agent_used=agent.agent_id,
                metadata={
                    "agent_name": agent.agent_name,
                    "agent_provider": agent.provider,
                    "model": model_used,
                },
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

    def _prepare_request_body(self, agent, step, content_type: str):
        """
        Prepare request body dynamically based on Content-Type header.

        Args:
            agent: ResolvedAgent with configuration
            step: NormalizedStep with step details
            content_type: Content-Type header value from config

        Returns:
            Tuple of (data, files) for requests library
            - For JSON: returns (payload_dict, None)
            - For multipart/form-data: returns (form_data_dict, files_dict)
            - For application/x-www-form-urlencoded: returns (form_data_dict, None)
        """
        # Base payload data
        base_data = {"query": step.description}

        # Normalize content type (remove charset and other parameters)
        content_type_normalized = content_type.lower().split(";")[0].strip()

        logger.info(f"Preparing request body for Content-Type: {content_type_normalized}")

        if content_type_normalized == "application/json":
            # JSON payload - return as dict for json parameter
            return base_data, None

        if content_type_normalized == "multipart/form-data":
            # Multipart form data - prepare form fields and files
            # For multipart, we send data as form fields
            form_data = {"query": step.description}

            # Files dict for multipart (empty for now, can be extended)
            files = {}

            # Check if there are any file attachments in the config or step metadata
            if agent.config.get("file_fields"):
                # If config specifies file fields, prepare them
                file_fields = agent.config.get("file_fields", {})
                for field_name, file_info in file_fields.items():
                    # This can be extended to handle actual file uploads
                    files[field_name] = (
                        file_info.get("filename", "file.txt"),
                        file_info.get("content", ""),
                        file_info.get("content_type", "text/plain"),
                    )

            return form_data, files

        if content_type_normalized == "application/x-www-form-urlencoded":
            # URL-encoded form data
            form_data = {"query": step.description}
            return form_data, None

        # Default to JSON for unknown content types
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

        # Build request payload
        payload = {"query": step.description}

        # Get Content-Type from headers (default to application/json)
        content_type = headers.get("Content-Type", "application/json")

        # Prepare request body based on Content-Type
        payload_data, files = self._prepare_request_body(agent, step, content_type)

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

        # Parse response
        result = response.json()

        if not result.get("success"):
            error_msg = result.get("error", "Unknown error")
            logger.error(f"Agent API returned error: {error_msg}")
            raise Exception(f"Agent API error: {error_msg}")

        # Extract both HTML and Markdown content
        html_content = result.get("html_content", "")
        md_content = result.get("md_content", "")

        logger.info(f"Agent API success for step: {step.step_id}")
        logger.info(
            f"Response contains - HTML: {len(html_content)} chars, MD: {len(md_content)} chars"
        )

        # Return as JSON string if both formats are present, otherwise return HTML only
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
        logger.warning("No content returned from agent API")
        return ""
