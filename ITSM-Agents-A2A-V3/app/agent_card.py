"""A2A Agent Card definition for the ITSM Orchestrator Agent."""

AGENT_CARD = {
    "name": "ITSM Orchestrator Agent",
    "description": "An A2A orchestrator agent for ITSM incident resolution. Analyzes ServiceNow tickets, finds similar past resolutions from enterprise knowledge, identifies code fixes, and applies them via GitHub with user approval.",
    "provider": "Integration Hub",
    "url": "http://localhost:8082",
    "version": "1.0.0",
    "documentationUrl": "http://localhost:8082/docs",
    "protocol": "a2a",
    "protocolVersion": "1.0",
    "capabilities": {
        "streaming": False,
        "pushNotifications": False,
        "stateTransitionHistory": True,
        "humanInTheLoop": True,
    },
    "authentication": {
        "schemes": ["Bearer"],
    },
    "skills": [
        {
            "id": "ticket-retriever",
            "name": "Ticket Retriever",
            "description": "Retrieve and query ServiceNow incidents and their work notes/comments directly via ServiceNow APIs. Acts as a fallback when LiteLLM MCP is unavailable.",
            "inputModes": ["text"],
            "outputModes": ["text"],
            "examples": [
                "Get incident details for INC0012345",
                "Fetch work notes for ticket INC0067890",
                "List open P1 incidents assigned to our team",
            ],
        },
        {
            "id": "itsm-ticket-analysis",
            "name": "ITSM Ticket Analysis",
            "description": "Analyze ITSM tickets from ServiceNow and search enterprise knowledge base for similar past incidents and their resolutions.",
            "inputModes": ["text"],
            "outputModes": ["text"],
            "examples": [
                "Find similar tickets to INC0012345",
                "Analyze incident resolution patterns",
                "Search enterprise knowledge for fix approaches",
            ],
        },
        {
            "id": "code-fix-planning",
            "name": "Code Fix Planning",
            "description": "Generate detailed fix plans by analyzing similar ticket resolutions and repository code structure. Identifies specific files and changes needed.",
            "inputModes": ["text"],
            "outputModes": ["text"],
            "examples": [
                "Generate fix plan for authentication bug",
                "Identify code changes from similar resolutions",
                "Create rollback strategy for code fix",
            ],
        },
        {
            "id": "code-fix-execution",
            "name": "Code Fix Execution",
            "description": "Apply approved code fixes by creating branches, making changes, committing, and creating pull requests on GitHub.",
            "inputModes": ["text"],
            "outputModes": ["text"],
            "examples": [
                "Apply fix and create PR",
                "Commit code changes with ticket reference",
                "Create feature branch for incident fix",
            ],
        },
        {
            "id": "github-integration",
            "name": "GitHub Integration",
            "description": "Full GitHub workflow integration: read repository files, create branches, commit changes, and open pull requests.",
            "inputModes": ["text"],
            "outputModes": ["text"],
            "examples": [
                "Read repository file structure",
                "Create branch and push changes",
                "Open pull request with description",
            ],
        },
    ],
    "defaultInputModes": ["text"],
    "defaultOutputModes": ["text"],
    "input_schema": {
        "input": {
            "type": "string",
            "description": "Natural language request or structured step prompt. Examples: 'Get incident details for INC0010001', 'Search tickets assigned to john.doe', 'Analyze repository https://github.com/org/repo'",
            "required": True,
        },
        "incident_number": {
            "type": "string",
            "description": "ServiceNow incident number (e.g. INC0010001)",
            "required": False,
        },
        "repo_url": {
            "type": "string",
            "description": "GitHub repository URL (e.g. https://github.com/org/repo)",
            "required": False,
        },
        "branch": {
            "type": "string",
            "description": "Git branch name (e.g. main)",
            "required": False,
            "default": "main",
        },
        "github_token": {
            "type": "string",
            "description": "GitHub Personal Access Token for private repos",
            "required": False,
        },
    },
}
