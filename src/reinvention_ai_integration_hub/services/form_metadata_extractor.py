"""
Form Metadata Extractor
Extracts structured form metadata from LLM response content:
context gathering forms, step refining forms, project init responses,
conversation titles, matching payloads, workflow IDs, and goals.

Extracted from JourneyBuilderService for single responsibility.
"""

import json
import logging
import re
import xml.etree.ElementTree as ET
from datetime import datetime

from models.chat_completion import ChatCompletionRequest

logger = logging.getLogger(__name__)


class FormMetadataExtractor:
    """Extracts structured metadata from LLM response content and conversation history."""

    # Keywords that identify a repo/GitHub-related context-gathering question.
    # Used by ITSM engineering to suppress duplicate prompts (Step 4 collects
    # repo details at execution time via in-step HITL).
    _REPO_QUESTION_KEYWORDS: tuple[str, ...] = (
        "repository",
        "repo",
        "github",
        "gitlab",
        "bitbucket",
        "codebase url",
        "branch",
        "access token",
        "personal access token",
    )

    # System-level / infrastructure questions that should never be asked
    # during context gathering.  These are pre-configured in the agent's
    # environment and are NOT user-level parameters.
    _SYSTEM_QUESTION_KEYWORDS: tuple[str, ...] = (
        "servicenow instance",
        "servicenow url",
        "servicenow credentials",
        "servicenow access",
        "service now instance",
        "service now url",
        "knowledge base",
        "knowledge management",
        "confluence",
        "sharepoint",
        "enterprise knowledge",
        "incident history",
        "internal documentation",
        "jira instance",
        "jira url",
        "jira access",
        "jira credentials",
        "salesforce instance",
        "salesforce url",
        "salesforce credentials",
        "itsm tool",
        "itsm platform",
        "itsm system",
        "ticketing system",
        "ticketing platform",
        "monitoring tool",
        "logging tool",
        "observability",
        "infrastructure access",
        "environment access",
        "production access",
        "staging access",
        "deployment pipeline",
        "ci/cd",
        "cicd",
        "similar incidents",
        "documented",
    )

    def _is_repo_related_question(self, question: str, options: list, free_text: str) -> bool:
        """Return True if the question/options/freeText mention repo/GitHub topics."""
        haystack = (question + " " + free_text).lower()
        for opt in options:
            label = opt.get("label", "") if isinstance(opt, dict) else str(opt)
            haystack += " " + label.lower()
        return any(kw in haystack for kw in self._REPO_QUESTION_KEYWORDS)

    def _is_system_level_question(self, question: str, options: list, free_text: str) -> bool:
        """Return True if the question asks about system-level infrastructure.

        These are pre-configured parameters (ServiceNow instance, knowledge
        base access, JIRA/Salesforce instances, CI/CD pipelines, etc.) that
        the agent already knows and should never prompt the user for.
        """
        haystack = (question + " " + free_text).lower()
        for opt in options:
            label = opt.get("label", "") if isinstance(opt, dict) else str(opt)
            haystack += " " + label.lower()
        return any(kw in haystack for kw in self._SYSTEM_QUESTION_KEYWORDS)

    def extract_context_gathering(
        self, content: str, *, suppress_repo_questions: bool = False,
        suppress_system_questions: bool = False,
    ) -> dict | None:
        """
        Extract CONTEXT_GATHERING form metadata from LLM response content.

        Supports the current JSON format {"question", "options", "freeTextLabel"}
        as well as legacy XML <metadata> blocks.

        Args:
            content: LLM response text to scan.
            suppress_repo_questions: When True, silently drop any question
                that mentions repository / GitHub / branch / token keywords.
                Used by ITSM engineering journeys where repo details are
                collected at execution time (Step 4 HITL), not during planning.

        Returns:
            context_gathering event dict if found, None otherwise
        """
        # ── JSON format (primary — current journey_builder.md prompt) ──────
        for raw in re.findall(r"```\s*json\s*\n?([\s\S]*?)```", content, re.IGNORECASE):
            raw = raw.strip()
            try:
                parsed = json.loads(raw)
            except Exception:
                continue
            # Must be a question-form object — skip arrays and hidden-metadata blocks
            if (
                not isinstance(parsed, dict)
                or "metadata" in parsed
                or "question" not in parsed
            ):
                continue

            question = parsed.get("question", "")
            options_raw = parsed.get("options", [])
            free_text_label = (parsed.get("freeTextLabel") or "").strip()

            options = []
            for opt in options_raw:
                if isinstance(opt, dict):
                    options.append(
                        {"value": opt.get("value", ""), "label": opt.get("label", "")}
                    )
                elif isinstance(opt, str):
                    options.append({"value": opt, "label": opt})

            # ── Suppress repo-related questions for ITSM engineering ──
            if suppress_repo_questions and self._is_repo_related_question(
                question, options, free_text_label
            ):
                logger.info(
                    "[context_gathering] Suppressed repo-related question "
                    "(suppress_repo_questions=True): %s",
                    question[:120],
                )
                continue

            # ── Suppress system-level / infrastructure questions ──
            if suppress_system_questions and self._is_system_level_question(
                question, options, free_text_label
            ):
                logger.info(
                    "[context_gathering] Suppressed system-level question "
                    "(suppress_system_questions=True): %s",
                    question[:120],
                )
                continue

            fields: list[dict] = []
            if question:
                fields.append(
                    {
                        "name": "question",
                        "type": "MULTI_SELECT",
                        "label": question,
                        "prompt": question,
                        "options": options,
                    }
                )
            if free_text_label:
                fields.append(
                    {
                        "name": "freeTextLabel",
                        "type": "TEXT",
                        "label": free_text_label,
                        "prompt": free_text_label,
                    }
                )

            if fields:
                logger.info(
                    f"[context_gathering] JSON form: question={bool(question)}, "
                    f"options={len(options)}, freeText={bool(free_text_label)}"
                )
                return {
                    "type": "context_gathering",
                    "timestamp": datetime.utcnow().isoformat(),
                    "message": "Context gathering form available",
                    "fields": fields,
                }

        # ── Legacy XML format ────────────────────────────────────────────────
        pattern = (
            r"CONTEXT_GATHERING:\s*```(?:xml)?\s*(<metadata[\s\S]*?</metadata>)\s*```"
        )
        match = re.search(pattern, content, re.IGNORECASE)

        if not match:
            all_metadata = re.findall(
                r"```(?:xml)?\s*(<metadata[\s\S]*?</metadata>)\s*```",
                content,
                re.IGNORECASE,
            )
            for xml_candidate in all_metadata:
                if (
                    "ProjectInit" in xml_candidate
                    or "ConversationTitle" in xml_candidate
                ):
                    continue
                if 'step="' in xml_candidate.lower():
                    continue
                context_indicators = [
                    "ClientName",
                    "PrimaryObjective",
                    "Constraints",
                    "Organisation",
                ]
                if any(ind in xml_candidate for ind in context_indicators):
                    match = type(
                        "Match", (), {"group": lambda self, n: xml_candidate}
                    )()
                    break

        if not match:
            return None

        try:
            xml_content = match.group(1).strip()
            root = ET.fromstring(xml_content)

            fields = []
            for field in root.findall("field"):
                field_data = {
                    "name": field.get("name", ""),
                    "type": field.get("type", "TEXT"),
                    "label": field.get("label", ""),
                }

                prompt_elem = field.find("prompt")
                if prompt_elem is not None and prompt_elem.text:
                    field_data["prompt"] = prompt_elem.text.strip()

                options = []
                for option in field.findall("option"):
                    if option.text:
                        options.append(option.text.strip())
                if options:
                    field_data["options"] = options

                fields.append(field_data)

            if fields:
                return {
                    "type": "context_gathering",
                    "timestamp": datetime.utcnow().isoformat(),
                    "message": "Context gathering form available",
                    "fields": fields,
                }

        except ET.ParseError as e:
            logger.warning(f"Failed to parse CONTEXT_GATHERING XML: {e}")
        except Exception as e:
            logger.warning(f"Error extracting context gathering: {e}")

        return None

    def extract_step_refining(self, content: str) -> dict | None:
        """
        Extract STEP_REFINING form metadata from LLM response content.

        Looks for metadata blocks with step-specific fields (fields with 'step' attribute).
        Supports both labeled (STEP_REFINING:) and unlabeled formats.

        Returns:
            step_refining event dict if found, None otherwise
        """
        pattern = r"STEP_REFINING:\s*```(?:xml)?\s*(<metadata[\s\S]*?</metadata>)\s*```"
        match = re.search(pattern, content, re.IGNORECASE)

        if not match:
            all_metadata = re.findall(
                r"```(?:xml)?\s*(<metadata[\s\S]*?</metadata>)\s*```",
                content,
                re.IGNORECASE,
            )
            for xml_candidate in all_metadata:
                if (
                    "ProjectInit" in xml_candidate
                    or "ConversationTitle" in xml_candidate
                ):
                    continue
                if 'step="' in xml_candidate.lower():
                    match = type(
                        "Match", (), {"group": lambda self, n: xml_candidate}
                    )()
                    break

        if not match:
            return None

        try:
            xml_content = match.group(1).strip()
            root = ET.fromstring(xml_content)

            fields = []
            for field in root.findall("field"):
                field_data = {
                    "name": field.get("name", ""),
                    "type": field.get("type", "TEXT"),
                    "label": field.get("label", ""),
                    "step": field.get("step", ""),
                }

                prompt_elem = field.find("prompt")
                if prompt_elem is not None and prompt_elem.text:
                    field_data["prompt"] = prompt_elem.text.strip()

                options = []
                for option in field.findall("option"):
                    if option.text:
                        options.append(option.text.strip())
                if options:
                    field_data["options"] = options

                fields.append(field_data)

            if fields:
                return {
                    "type": "step_refining",
                    "timestamp": datetime.utcnow().isoformat(),
                    "message": "Step refining questions available",
                    "fields": fields,
                }

        except ET.ParseError as e:
            logger.warning(f"Failed to parse STEP_REFINING XML: {e}")
        except Exception as e:
            logger.warning(f"Error extracting step refining: {e}")

        return None

    def _extract_hidden_field_from_json(
        self, content: str, field_name: str
    ) -> str | None:
        """
        Extract a HIDDEN field value from JSON metadata blocks.

        Handles both code-fenced (```json ... ```) and raw inline formats
        matching: {"metadata":{"fields":[{"name":"<field_name>","type":"HIDDEN","value":"..."}]}}
        """
        candidates: list[str] = []

        for raw in re.findall(r"```\s*json\s*\n?([\s\S]*?)```", content, re.IGNORECASE):
            candidates.append(raw.strip())

        for m in re.finditer(r'\{"metadata"\s*:', content):
            start = m.start()
            depth = 0
            for i in range(start, min(start + 500, len(content))):
                if content[i] == "{":
                    depth += 1
                elif content[i] == "}":
                    depth -= 1
                    if depth == 0:
                        candidates.append(content[start : i + 1])
                        break

        for raw in candidates:
            try:
                parsed = json.loads(raw)
            except Exception:
                continue
            if not isinstance(parsed, dict) or "metadata" not in parsed:
                continue
            fields = parsed.get("metadata", {}).get("fields", [])
            if not isinstance(fields, list):
                continue
            for field in fields:
                if (
                    isinstance(field, dict)
                    and field.get("name") == field_name
                    and (field.get("type") or "").upper() == "HIDDEN"
                ):
                    value = field.get("value", "")
                    if value:
                        return value
        return None

    def extract_project_init_response(self, content: str) -> dict | None:
        """
        Extract PROJECT_INIT_RESPONSE metadata from LLM response content.

        Looks for metadata blocks with the hidden ProjectInit field.
        """
        # JSON format (primary): {"metadata":{"fields":[{"name":"ProjectInit","type":"HIDDEN","value":"true"}]}}
        json_value = self._extract_hidden_field_from_json(content, "ProjectInit")
        if json_value is not None:
            value = json_value.lower() == "true"
            logger.info(f"Extracted ProjectInit (JSON): {value}")
            return {
                "type": "project_init_response",
                "timestamp": datetime.utcnow().isoformat(),
                "project_init": value,
                "message": f"Project initialization: {'enabled' if value else 'informal session'}",
            }

        # Pattern 1: Look for PROJECT_INIT_RESPONSE: followed by XML code block
        pattern = r"PROJECT_INIT_RESPONSE:\s*```(?:xml)?\s*(<metadata[\s\S]*?</metadata>)\s*```"
        match = re.search(pattern, content, re.IGNORECASE)

        # Pattern 2: Look for any metadata block containing ProjectInit field
        if not match:
            pattern2 = (
                r"```(?:xml)?\s*(<metadata[^`]*ProjectInit[^`]*</metadata>)\s*```"
            )
            match = re.search(pattern2, content, re.IGNORECASE)

        # Pattern 3: Look for raw metadata block with ProjectInit (no code fencing)
        if not match:
            pattern3 = r"(<metadata[^<]*<field[^>]*ProjectInit[^>]*>[^<]*</metadata>)"
            match = re.search(pattern3, content, re.IGNORECASE | re.DOTALL)

        # Pattern 4: Look for field tag with ProjectInit - any attribute order
        if not match:
            pattern4 = r'<field[^>]*name\s*=\s*["\']ProjectInit["\'][^>]*value\s*=\s*["\']([^"\']+)["\'][^>]*/?\s*>'
            match4 = re.search(pattern4, content, re.IGNORECASE)
            if not match4:
                pattern4b = r'<field[^>]*value\s*=\s*["\']([^"\']+)["\'][^>]*name\s*=\s*["\']ProjectInit["\'][^>]*/?\s*>'
                match4 = re.search(pattern4b, content, re.IGNORECASE)
            if match4:
                value = match4.group(1).lower() == "true"
                logger.info(f"Extracted ProjectInit (pattern4): {value}")
                return {
                    "type": "project_init_response",
                    "timestamp": datetime.utcnow().isoformat(),
                    "project_init": value,
                    "message": f"Project initialization: {'enabled' if value else 'informal session'}",
                }

        if not match:
            return None

        try:
            xml_content = match.group(1).strip()
            xml_content = re.sub(r"<field([^>]*)/>", r"<field\1></field>", xml_content)
            root = ET.fromstring(xml_content)

            for field in root.findall("field"):
                if field.get("name") == "ProjectInit":
                    value = field.get("value", "false").lower() == "true"
                    logger.info(f"Extracted ProjectInit (XML): {value}")
                    return {
                        "type": "project_init_response",
                        "timestamp": datetime.utcnow().isoformat(),
                        "project_init": value,
                        "message": f"Project initialization: {'enabled' if value else 'informal session'}",
                    }

        except ET.ParseError as e:
            logger.warning(f"Failed to parse PROJECT_INIT_RESPONSE XML: {e}")
        except Exception as e:
            logger.warning(f"Error extracting project init response: {e}")

        return None

    def extract_conversation_title(self, content: str) -> dict | None:
        """
        Extract CONVERSATION_TITLE metadata from LLM response content.
        """
        # JSON format (primary): {"metadata":{"fields":[{"name":"ConversationTitle","type":"HIDDEN","value":"..."}]}}
        json_title = self._extract_hidden_field_from_json(content, "ConversationTitle")
        if json_title:
            logger.info(f"Extracted ConversationTitle (JSON): {json_title}")
            return {
                "type": "conversation_title",
                "timestamp": datetime.utcnow().isoformat(),
                "title": json_title,
                "message": f"Conversation title: {json_title}",
            }

        # Pattern 1: Look for CONVERSATION_TITLE: followed by XML code block
        pattern = (
            r"CONVERSATION_TITLE:\s*```(?:xml)?\s*(<metadata[\s\S]*?</metadata>)\s*```"
        )
        match = re.search(pattern, content, re.IGNORECASE)

        # Pattern 2: Look for any metadata block containing ConversationTitle field
        if not match:
            pattern2 = (
                r"```(?:xml)?\s*(<metadata[^`]*ConversationTitle[^`]*</metadata>)\s*```"
            )
            match = re.search(pattern2, content, re.IGNORECASE)

        # Pattern 3: Look for self-closing field tag with ConversationTitle
        if not match:
            pattern3 = (
                r'<field\s+name="ConversationTitle"\s+type="HIDDEN"\s+value="([^"]+)"'
            )
            match3 = re.search(pattern3, content, re.IGNORECASE)
            if match3:
                title = match3.group(1)
                if title:
                    logger.info(f"Extracted ConversationTitle (pattern3): {title}")
                    return {
                        "type": "conversation_title",
                        "timestamp": datetime.utcnow().isoformat(),
                        "title": title,
                        "message": f"Conversation title: {title}",
                    }
            return None

        if not match:
            return None

        try:
            xml_content = match.group(1).strip()
            xml_content = re.sub(r"<field([^>]*)/>", r"<field\1></field>", xml_content)
            root = ET.fromstring(xml_content)

            for field in root.findall("field"):
                if (
                    field.get("name") == "ConversationTitle"
                    and field.get("type") == "HIDDEN"
                ):
                    title = field.get("value", "")
                    if title:
                        logger.info(f"Extracted ConversationTitle: {title}")
                        return {
                            "type": "conversation_title",
                            "timestamp": datetime.utcnow().isoformat(),
                            "title": title,
                            "message": f"Conversation title: {title}",
                        }

        except ET.ParseError as e:
            logger.warning(f"Failed to parse CONVERSATION_TITLE XML: {e}")
        except Exception as e:
            logger.warning(f"Error extracting conversation title: {e}")

        return None

    def extract_matching_payload(self, messages) -> dict | None:
        """
        Extract agent-matching payload from any message.
        Checks user and assistant messages for valid execution JSON.

        Returns:
            Matching payload dict if found, None otherwise
        """
        # Search newest→oldest so we always pick up the most recent payload
        for msg in reversed(messages):
            content = (
                msg.text_content
                if hasattr(msg, "text_content")
                else (msg.content or "")
            )

            # Strategy 0: Extract from <!-- EXECUTION_PAYLOAD --> HTML comment
            exec_match = re.search(
                r"<!--\s*EXECUTION_PAYLOAD\s*```(?:json)?\s*([\s\S]*?)```\s*-->",
                content,
            )
            if exec_match:
                try:
                    payload = json.loads(exec_match.group(1).strip())
                    if (
                        "matches" in payload
                        and isinstance(payload.get("matches"), list)
                        and len(payload["matches"]) > 0
                    ):
                        logger.info(
                            f"Found execution payload in {msg.role} message (HTML comment)"
                        )
                        # TODO - Market Research UMP - Demo (Not product due to scripted flow)
                        # Debug logging to trace toolMetadata extraction from EXECUTION_PAYLOAD
                        for m in payload.get("matches", []):
                            if m.get("toolMetadata"):
                                logger.info(
                                    f"[PAYLOAD-EXTRACT] Step {m.get('stepNumber')} has "
                                    f"toolMetadata: {m['toolMetadata'].get('tool_name')}"
                                )
                        return payload
                except json.JSONDecodeError:
                    pass

            # Strategy 1: Try parsing entire message content as JSON
            try:
                content_stripped = content.strip()
                if content_stripped.startswith("{"):
                    payload = json.loads(content_stripped)
                    if (
                        "matches" in payload
                        and isinstance(payload.get("matches"), list)
                        and len(payload["matches"]) > 0
                    ):
                        logger.info(
                            f"Found execution payload in {msg.role} message (direct JSON)"
                        )
                        return payload
            except json.JSONDecodeError:
                pass

            # Strategy 2: Extract from markdown code blocks
            if "```json" in content or "```" in content:
                try:
                    json_match = re.search(
                        r"```(?:json)?\s*({[\s\S]*?})\s*```", content
                    )
                    if json_match:
                        payload = json.loads(json_match.group(1))
                        if (
                            "matches" in payload
                            and isinstance(payload.get("matches"), list)
                            and len(payload["matches"]) > 0
                        ):
                            logger.info(
                                f"Found execution payload in {msg.role} message (markdown block)"
                            )
                            return payload
                except (json.JSONDecodeError, AttributeError):
                    pass

            # Strategy 3: Look for inline JSON with matches key
            if '"matches"' in content:
                try:
                    start_idx = content.find("{")
                    if start_idx != -1:
                        for end_idx in range(len(content), start_idx, -1):
                            try:
                                json_str = content[start_idx:end_idx]
                                payload = json.loads(json_str)
                                if (
                                    "matches" in payload
                                    and isinstance(payload.get("matches"), list)
                                    and len(payload["matches"]) > 0
                                ):
                                    logger.info(
                                        f"Found execution payload in {msg.role} message (inline JSON)"
                                    )
                                    return payload
                            except json.JSONDecodeError:
                                continue
                except Exception as e:
                    logger.debug(f"Failed to extract inline JSON: {e}")

        return None

    def extract_workflow_id_from_context(
        self,
        request: ChatCompletionRequest,
    ) -> str | None:
        """
        Find the active workflow_id for this request by scanning the
        conversation history for workflow_id markers embedded in assistant
        messages (e.g. ``<!-- workflow_id: `j-xxx` -->``).

        Returns the most-recent workflow_id found, or ``None`` if no
        workflow exists in the conversation (→ new journey).
        """

        # Strategy 1: Scan conversation for explicit workflow_id markers.
        # Supports the current comment tag format:
        #   <!-- workflow_id: `j-8646a107225d` -->
        # and JSON/event payload patterns containing "workflow_id".
        explicit_patterns = [
            re.compile(
                r"<!--\s*workflow_id\s*:\s*`?([A-Za-z0-9][A-Za-z0-9_-]*)`?\s*-->",
                re.IGNORECASE,
            ),
            re.compile(
                r"[\"']workflow_id[\"']\s*:\s*[\"']([A-Za-z0-9][A-Za-z0-9_-]*)[\"']",
                re.IGNORECASE,
            ),
            re.compile(
                r"workflow_id\s*:\s*`?([A-Za-z0-9][A-Za-z0-9_-]*)`?",
                re.IGNORECASE,
            ),
        ]
        for msg in reversed(request.messages):
            _txt = (
                msg.text_content
                if hasattr(msg, "text_content")
                else (msg.content or "")
            )
            if msg.role != "assistant" or not _txt:
                continue

            for pattern in explicit_patterns:
                m = pattern.search(_txt)
                if not m:
                    continue
                candidate = m.group(1)
                if candidate.startswith(("wf-", "WF_")):
                    return candidate

        # Strategy 2: Legacy pattern scan for wf- / WF_ IDs in assistant text.
        pattern = re.compile(r"`?(wf-[0-9a-f]{12}|WF_\d{6}_\d{2})`?", re.IGNORECASE)
        for msg in reversed(request.messages):
            _txt = (
                msg.text_content
                if hasattr(msg, "text_content")
                else (msg.content or "")
            )
            if msg.role == "assistant" and _txt:
                m = pattern.search(_txt)
                if m:
                    return m.group(1)
        return None

    @staticmethod
    def extract_goal_from_messages(messages: list) -> str:
        """Return the content of the last user message as the planning goal."""
        for msg in reversed(messages):
            _txt = (
                msg.text_content
                if hasattr(msg, "text_content")
                else (msg.content or "")
            )
            if msg.role == "user" and _txt:
                return _txt.strip()
        return "Unnamed goal"

    def build_basic_context_string(self, messages: list) -> str:
        """
        Build a light context string from conversation history for the preview MCP call.
        """
        if not messages:
            return "Transformation journey — context to be gathered"

        user_turns = [
            (
                msg.text_content
                if hasattr(msg, "text_content")
                else (msg.content or "")
            ).strip()
            for msg in messages
            if hasattr(msg, "role") and msg.role == "user" and msg.content
        ]

        recent_turns = user_turns[-6:]
        if not recent_turns:
            return "Transformation journey — context to be gathered"

        context = " | ".join(recent_turns)
        if len(context) > 600:
            context = context[:600] + "..."
        return context
