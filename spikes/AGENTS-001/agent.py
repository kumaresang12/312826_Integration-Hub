"""LangGraph agent with configurable personas."""
from typing import TypedDict, Annotated, List
import operator
import time
from pathlib import Path
from botocore.config import Config as BotoConfig
from langchain_aws import ChatBedrock
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.graph import StateGraph, END
from config import Config


class AgentState(TypedDict):
    """State for the LangGraph agent."""
    messages: Annotated[List, operator.add]
    user_query: str
    file_context: str
    agent_type_override: str
    output_format: str
    extra_instructions: str


class Agent:
    """LangGraph agent with configurable persona-based responses."""
    
    _agent_persona_cache = {}
    
    VALID_OUTPUT_FORMATS = {"md", "html", "both"}
    
    MARKDOWN_FORMAT = """## Output Format
Respond in clean, well-structured Markdown:
- Use `#` for main title, `##` for sections, `###` for subsections
- Use markdown tables (`| Col1 | Col2 |`) for structured data
- Use **bold** for key terms and numbers
- Use bullet points (`-`) and numbered lists (`1.`)
- Use `backticks` for technical terms
- Use > blockquotes for important callouts or recommendations
- Do NOT include any HTML tags

## Response Length
- Be BRIEF and focused — prefer summaries over exhaustive detail
- Tables: max 8-10 rows. If more, show top items and add "... and N more"
- Bullet lists: max 5-7 items per section
- Aim for a complete but concise response that fits within a single screen
- Always finish every section, table, and list — never leave content incomplete"""
    
    def __init__(self):
        """Initialize the agent with Bedrock LLM."""
        Config.validate()
        
        boto_config = BotoConfig(
            read_timeout=Config.BEDROCK_READ_TIMEOUT,
            connect_timeout=Config.BEDROCK_CONNECT_TIMEOUT,
            retries={"max_attempts": 2, "mode": "adaptive"}
        )
        
        self.llm = ChatBedrock(
            model_id=Config.MODEL_ID,
            region_name=Config.AWS_REGION,
            credentials_profile_name=None,
            model_kwargs={
                "max_tokens": Config.MAX_TOKENS,
                "temperature": Config.TEMPERATURE,
            },
            aws_access_key_id=Config.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=Config.AWS_SECRET_ACCESS_KEY,
            config=boto_config,
        )
        
        self.agent_type = Config.AGENT_TYPE.lower().strip()
        self.output_format = Config.OUTPUT_FORMAT if Config.OUTPUT_FORMAT in self.VALID_OUTPUT_FORMATS else "md"
        
        if not Agent._agent_persona_cache:
            self._load_all_agent_personas()
        
        self.graph = self._build_graph()
    
    def _load_all_agent_personas(self):
        """Auto-discover and load all .md files from the agents folder."""
        try:
            agents_path = Path(Config.AGENT_SKILLS_PATH)
            if not agents_path.exists():
                print(f"Warning: Agent skills path not found: {agents_path}")
                return
            
            for md_file in sorted(agents_path.glob("*.md")):
                agent_key = md_file.stem
                with open(md_file, 'r', encoding='utf-8') as f:
                    Agent._agent_persona_cache[agent_key] = f.read()
            
            print(f"  Loaded {len(Agent._agent_persona_cache)} agent personas: "
                  f"{', '.join(Agent._agent_persona_cache.keys())}")
            
            if self.agent_type:
                if self.agent_type in Agent._agent_persona_cache:
                    print(f"  Default persona: {self.agent_type}")
                else:
                    print(f"  Warning: AGENT_TYPE '{self.agent_type}' not found in {agents_path}. "
                          f"Available: {', '.join(Agent._agent_persona_cache.keys())}")
                    self.agent_type = ""
            
            print(f"  Output format: {self.output_format}")
        except Exception as e:
            print(f"Error loading agent personas: {e}")
    
    def _resolve_agent_type(self, override: str = None) -> str:
        """Resolve which agent type to use. Priority: override > .env > none."""
        candidate = (override or "").lower().strip()
        if candidate and candidate in Agent._agent_persona_cache:
            return candidate
        if candidate:
            print(f"Warning: agent_type '{candidate}' not available, "
                  f"falling back to '{self.agent_type}'")
        return self.agent_type
    
    def _resolve_output_format(self, override: str = None) -> str:
        """Resolve output format. Priority: override > .env > md."""
        candidate = (override or "").lower().strip()
        if candidate in self.VALID_OUTPUT_FORMATS:
            return candidate
        return self.output_format
    
    def _get_persona_for_format(self, agent_type_override: str = None, fmt: str = "md") -> str:
        """Return persona string appropriate for the requested format."""
        resolved = self._resolve_agent_type(agent_type_override)
        if not resolved or resolved not in Agent._agent_persona_cache:
            return ""
        
        content = Agent._agent_persona_cache[resolved]
        
        if fmt == "html":
            return content + "\n\n---\n\n"
        
        idx = content.find("## Output Format")
        core = content[:idx].rstrip() if idx > 0 else content
        return core + "\n\n" + self.MARKDOWN_FORMAT + "\n\n---\n\n"
    
    def _build_graph(self) -> StateGraph:
        """Build the LangGraph workflow."""
        workflow = StateGraph(AgentState)
        workflow.add_node("process", self._handle_query)
        workflow.set_entry_point("process")
        workflow.add_edge("process", END)
        return workflow.compile()
    
    def _handle_query(self, state: AgentState) -> AgentState:
        """Process a user query with the resolved persona."""
        user_query = state.get("user_query", "")
        file_context = state.get("file_context", "")
        extra_instructions = state.get("extra_instructions", "")
        agent_type_override = state.get("agent_type_override")
        fmt = state.get("output_format", "md")
        max_tokens_override = state.get("max_tokens_override", 0)
        
        persona = self._get_persona_for_format(agent_type_override, fmt)
        
        context_block = ""
        if file_context:
            context_block = f"## Uploaded File Context:\n{file_context}\n\n"
        
        instructions_block = ""
        if extra_instructions:
            instructions_block = f"## Additional Instructions\n{extra_instructions}\n\n"
        
        system_prompt = f"""{persona}{context_block}{instructions_block}## User Query:
{user_query}

Respond based on your expertise and instructions above. If file context is provided, use it to inform your response. Follow any additional instructions provided."""
        
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_query)
        ]
        
        if max_tokens_override and max_tokens_override != Config.MAX_TOKENS:
            llm = self.llm.bind(max_tokens=max_tokens_override)
        else:
            llm = self.llm
        response = llm.invoke(messages)
        
        state["messages"] = [
            {"role": "user", "content": user_query},
            {"role": "assistant", "content": response.content}
        ]
        
        return state
    
    def _invoke_graph(self, query: str, agent_type: str, fmt: str,
                      file_context: str = "", extra_instructions: str = "",
                      max_tokens_override: int = 0) -> str:
        """Single graph invocation."""
        start = time.time()
        initial_state = {
            "messages": [],
            "user_query": query,
            "file_context": file_context,
            "extra_instructions": extra_instructions,
            "agent_type_override": agent_type,
            "output_format": fmt,
            "max_tokens_override": max_tokens_override,
        }
        result = self.graph.invoke(initial_state)
        elapsed = time.time() - start
        content = result["messages"][-1]["content"] if result["messages"] else "No response generated."
        print(f"  LLM call [{fmt}]: {elapsed:.1f}s, {len(content)} chars")
        return content
    
    def run_query(self, query: str, agent_type: str = None, output_format: str = None,
                  file_context: str = "", extra_instructions: str = "") -> dict:
        """Run a query. Returns dict with 'html_content', 'md_content', 'output_format'."""
        fmt = self._resolve_output_format(output_format)
        
        html_content = ""
        md_content = ""
        
        if fmt in ("html", "both"):
            html_content = self._invoke_graph(query, agent_type, "html", file_context, extra_instructions)
        
        if fmt in ("md", "both"):
            md_content = self._invoke_graph(query, agent_type, "md", file_context, extra_instructions)
        
        return {"html_content": html_content, "md_content": md_content, "output_format": fmt}
