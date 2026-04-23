"""FastAPI backend for the Agent."""
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, field_validator
from typing import Optional, List, Tuple
from pathlib import Path
import re
import csv
import io

from agent import Agent
from config import Config
from services.builder import BuilderService
from services.deployer import DeployerService
from services.cloud.aws import AWSS3Provider, AWSECSDeployer, AWSLambdaDeployer
from services.gitlab_pusher import GitLabPusher

BASE_DIR = Path(__file__).parent

MAX_FILE_SIZE = 2 * 1024 * 1024  # 2MB per file
MAX_FILES = 5

SUPPORTED_EXTENSIONS = {".txt", ".md", ".xlsx", ".docx", ".pdf"}

agent: Optional[Agent] = None
builder_service: Optional[BuilderService] = None
deployer_service: Optional[DeployerService] = None


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize agent and services on startup, clean up on shutdown."""
    global agent, builder_service, deployer_service
    print("Initializing agent...")
    agent = Agent()
    default_persona = agent.agent_type or "none (default behavior)"
    loaded = list(Agent._agent_persona_cache.keys())
    print(f"Agent ready! Default persona: {default_persona}")
    print(f"  Output format: {agent.output_format}")
    print(f"  Available personas: {', '.join(loaded)}")

    # Initialize cloud services if S3 bucket is configured
    if Config.S3_BUCKET_NAME:
        try:
            s3_provider = AWSS3Provider(
                bucket_name=Config.S3_BUCKET_NAME,
                region=Config.AWS_REGION,
                aws_access_key_id=Config.AWS_ACCESS_KEY_ID,
                aws_secret_access_key=Config.AWS_SECRET_ACCESS_KEY,
            )
            # Optionally initialise GitLab pusher (non-blocking if missing/mis-configured)
            _gitlab_pusher = None
            if Config.GITLAB_ENABLED:
                try:
                    _gitlab_pusher = GitLabPusher(
                        gitlab_url=Config.GITLAB_URL,
                        pat=Config.GITLAB_PAT,
                        namespace=Config.GITLAB_NAMESPACE,
                        default_branch=Config.GITLAB_DEFAULT_BRANCH,
                    )
                    print(f"  GitLab push enabled ({Config.GITLAB_URL}/{Config.GITLAB_NAMESPACE})")
                except Exception as gl_init_err:
                    print(f"  GitLab push disabled (config error): {gl_init_err}")

            builder_service = BuilderService(
                agent=agent,
                storage_provider=s3_provider,
                builds_base_dir=Config.BUILDS_BASE_DIR,
                s3_prefix=Config.S3_BUILDS_PREFIX,
                lambda_runtime=Config.LAMBDA_RUNTIME,
                gitlab_pusher=_gitlab_pusher,
            )
            print(f"  Builder service ready (S3: {Config.S3_BUCKET_NAME})")

            if Config.DEPLOY_TARGET == "ecs":
                _deployer = AWSECSDeployer(
                    region=Config.AWS_REGION,
                    cluster_name=Config.ECS_CLUSTER_NAME,
                    service_name=Config.ECS_SERVICE_NAME,
                    ecr_repo=Config.ECR_REPO_URI,
                    task_family=Config.ECS_TASK_FAMILY,
                    subnets=Config.ECS_SUBNETS.split(',') if Config.ECS_SUBNETS else [],
                    security_groups=Config.ECS_SECURITY_GROUPS.split(',') if Config.ECS_SECURITY_GROUPS else [],
                    execution_role_arn=Config.ECS_EXECUTION_ROLE_ARN,
                    task_role_arn=Config.ECS_TASK_ROLE_ARN,
                    s3_bucket=Config.S3_BUCKET_NAME,
                    aws_access_key_id=Config.AWS_ACCESS_KEY_ID,
                    aws_secret_access_key=Config.AWS_SECRET_ACCESS_KEY,
                )
                print(f"  Deployer service ready (ECS cluster: {Config.ECS_CLUSTER_NAME})")
            else:
                _deployer = AWSLambdaDeployer(
                    region=Config.AWS_REGION,
                    function_name=Config.LAMBDA_FUNCTION_NAME,
                    role_arn=Config.LAMBDA_ROLE_ARN,
                    s3_bucket=Config.S3_BUCKET_NAME,
                    runtime=Config.LAMBDA_RUNTIME,
                    memory_size=Config.LAMBDA_MEMORY,
                    timeout=Config.LAMBDA_TIMEOUT,
                    aws_access_key_id=Config.AWS_ACCESS_KEY_ID,
                    aws_secret_access_key=Config.AWS_SECRET_ACCESS_KEY,
                )
                print(f"  Deployer service ready (Lambda: {Config.LAMBDA_FUNCTION_NAME or 'agent-deployed-app'})")

            deployer_service = DeployerService(
                storage_provider=s3_provider,
                deployment_provider=_deployer,
            )
        except Exception as e:
            print(f"  Warning: Cloud services not initialized: {e}")
            print(f"  Build/Deploy endpoints will return 503.")
    else:
        print("  S3_BUCKET_NAME not set — build/deploy endpoints disabled")

    yield  # Application runs here


app = FastAPI(title="Agent API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class QueryResponse(BaseModel):
    """Response model for queries."""
    success: bool
    html_content: str = ""
    md_content: str = ""
    output_format: str = "md"
    agent_type: Optional[str] = None
    files_processed: int = 0
    error: Optional[str] = None


class BuildResponse(BaseModel):
    """Response model for build operations."""
    success: bool
    build_number: str = ""
    project_name: str = ""
    description: str = ""
    s3_path: str = ""
    presigned_url: str = ""
    files_count: int = 0
    timestamp: str = ""
    error: Optional[str] = None
    # GitLab fields (populated when GITLAB_ENABLED=true)
    gitlab_enabled: bool = False
    gitlab_repo_url: str = ""
    gitlab_branch: str = ""
    gitlab_namespace: str = ""
    gitlab_project_url: str = ""
    gitlab_project_id: int = 0


class DeployRequest(BaseModel):
    """Request model for the deployment agent endpoint."""
    build_s3_path: str
    build_number: str
    environment: str = "staging"
    cloud_provider: str = "aws"
    service_config: Optional[dict] = None

    @field_validator("build_s3_path", "build_number")
    @classmethod
    def not_empty(cls, v: str) -> str:
        """Validate required fields are not blank."""
        if not v or not v.strip():
            raise ValueError("Field must not be empty")
        return v.strip()

    @field_validator("environment")
    @classmethod
    def valid_environment(cls, v: str) -> str:
        """Validate environment is a known value."""
        allowed = {"staging", "production", "development"}
        if v.strip().lower() not in allowed:
            raise ValueError(f"environment must be one of: {', '.join(sorted(allowed))}")
        return v.strip().lower()


class DeployResponse(BaseModel):
    """Response model for deployment operations."""
    success: bool
    deployment_id: str = ""
    build_number: str = ""
    cloud_provider: str = ""
    service_name: str = ""
    cluster_name: str = ""
    task_definition: str = ""
    image_uri: str = ""
    app_url: str = ""
    status: str = ""
    health_check: str = ""
    message: str = ""
    timestamp: str = ""
    error: Optional[str] = None



@app.get("/")
async def root():
    """Serve main frontend."""
    return FileResponse(BASE_DIR / "ui/frontend_agents.html", media_type="text/html")


@app.get("/agents")
async def agents_frontend():
    """Serve multi-agent test frontend."""
    return FileResponse(BASE_DIR / "ui/frontend_agents.html", media_type="text/html")


@app.get("/api/health")
async def health():
    """Health check."""
    return {
        "status": "healthy",
        "agent_ready": agent is not None,
        "builder_ready": builder_service is not None,
        "deployer_ready": deployer_service is not None,
    }


@app.get("/api/agents")
async def list_agents():
    """List available agent types and the current default."""
    return {
        "default_agent_type": agent.agent_type if agent else "",
        "default_output_format": agent.output_format if agent else "md",
        "available_agents": list(Agent._agent_persona_cache.keys()),
        "valid_output_formats": list(Agent.VALID_OUTPUT_FORMATS),
    }


@app.post("/api/query", response_model=QueryResponse)
async def process_query(
    query: str = Form(...),
    agent_type: Optional[str] = Form(None),
    output_format: Optional[str] = Form(None),
    deliverable: Optional[str] = Form(None),
    methodology: Optional[str] = Form(None),
    industry: Optional[str] = Form(None),
    constraints: Optional[str] = Form(None),
    target_audience: Optional[str] = Form(None),
    input_type: Optional[str] = Form(None),
    files: List[UploadFile] = File(default=[]),
):
    """Process user query with optional file uploads and advanced options."""
    if agent is None:
        raise HTTPException(status_code=503, detail="Agent not initialized")
    
    try:
        resolved_agent = agent._resolve_agent_type(agent_type)
        resolved_format = agent._resolve_output_format(output_format)
        agent_label = resolved_agent or "none"
        
        file_context, files_count = await extract_file_context(files)
        extra_instructions = build_extra_instructions(
            deliverable=deliverable, methodology=methodology,
            industry=industry, constraints=constraints,
            target_audience=target_audience, input_type=input_type,
        )
        
        print(f"\n{'='*80}")
        print(f"Query: {query} [Agent: {agent_label}] [Format: {resolved_format}] [Files: {files_count}]")
        if extra_instructions:
            print(f"  Advanced: {extra_instructions[:120]}")
        print(f"{'='*80}")
        
        result = agent.run_query(
            query,
            agent_type=agent_type,
            output_format=output_format,
            file_context=file_context,
            extra_instructions=extra_instructions,
        )
        
        html_content = extract_html_content(result["html_content"]) if result["html_content"] else ""
        md_content = clean_markdown(result["md_content"]) if result["md_content"] else ""
        
        print(f"Response [{resolved_format}]: HTML {len(html_content)} chars, MD {len(md_content)} chars")
        
        return QueryResponse(
            success=True,
            html_content=html_content,
            md_content=md_content,
            output_format=result["output_format"],
            agent_type=resolved_agent or None,
            files_processed=files_count,
        )
        
    except Exception as e:
        print(f"Error: {str(e)}")
        return QueryResponse(
            success=False,
            html_content="",
            error=str(e)
        )


# --- Coding Agent: Build Endpoint ---

@app.post("/api/build", response_model=BuildResponse)
async def create_build(
    product_requirements: str = Form(...),
    project_name: Optional[str] = Form(None),
    files: List[UploadFile] = File(default=[]),
):
    """Generate application code from product requirements and upload build to S3.

    Accepts product requirements as a form field plus optional architecture/design
    documents (PDF, DOCX, TXT, MD) as file uploads. The tech stack is always
    Python FastAPI backend + simple HTML frontend — uploaded files provide
    additional context but cannot change this constraint.
    """
    if not product_requirements or not product_requirements.strip():
        raise HTTPException(status_code=422, detail="product_requirements must not be empty")

    if builder_service is None:
        raise HTTPException(
            status_code=503,
            detail="Builder service not initialized. Set S3_BUCKET_NAME in .env.",
        )

    try:
        file_context, files_count = await extract_file_context(files)
        result = builder_service.generate_build(
            product_requirements=product_requirements.strip(),
            project_name=project_name,
            file_context=file_context,
        )
        if files_count:
            print(f"  Build: {files_count} architecture doc(s) used as context")

        # Check if guardrail blocked the request
        if not result.get("success") and result.get("error"):
            return BuildResponse(
                success=False,
                build_number=result.get("build_number", ""),
                error=result["error"],
            )

        # Presigned URL for the source zip is generated inside generate_build
        presigned_url = result.get("presigned_url", "") if result.get("success") else ""

        # Build GitLab metadata for the response
        gitlab_repo_url = result.get("gitlab_repo_url", "")
        gitlab_project_id = result.get("gitlab_project_id", 0)
        gitlab_branch = result.get("build_number", "") if gitlab_repo_url else ""
        gitlab_project_url = f"{gitlab_repo_url}/-/tree/{gitlab_branch}" if gitlab_repo_url and gitlab_branch else ""

        return BuildResponse(
            success=result["success"],
            build_number=result["build_number"],
            project_name=result["project_name"],
            description=result["description"],
            s3_path=result["s3_path"],
            presigned_url=presigned_url,
            files_count=result["files_count"],
            timestamp=result["timestamp"],
            gitlab_enabled=Config.GITLAB_ENABLED,
            gitlab_repo_url=gitlab_repo_url,
            gitlab_branch=gitlab_branch,
            gitlab_namespace=Config.GITLAB_NAMESPACE if Config.GITLAB_ENABLED else "",
            gitlab_project_url=gitlab_project_url,
            gitlab_project_id=gitlab_project_id,
        )
    except Exception as e:
        print(f"Build error: {e}")
        return BuildResponse(success=False, error=str(e))


@app.get("/api/builds")
async def list_builds(project_name: str = ""):
    """List available builds in S3."""
    if builder_service is None:
        raise HTTPException(
            status_code=503,
            detail="Builder service not initialized. Set S3_BUCKET_NAME in .env.",
        )
    builds = builder_service.list_builds(project_name)
    return {"builds": builds}


# --- Deployment Agent: Deploy Endpoints ---

@app.post("/api/deploy", response_model=DeployResponse)
async def deploy_build(request: DeployRequest):
    """Deploy a build from S3 to the target container service (ECS).

    Accepts the S3 build directory and build number, downloads the build,
    builds a Docker image, pushes to ECR, and updates the ECS service.
    """
    if deployer_service is None:
        raise HTTPException(
            status_code=503,
            detail="Deployer service not initialized. Set S3_BUCKET_NAME and ECS config in .env.",
        )

    if request.cloud_provider != "aws":
        raise HTTPException(
            status_code=400,
            detail=f"Cloud provider '{request.cloud_provider}' not yet supported. Currently: aws",
        )

    try:
        result = deployer_service.deploy_build(
            build_s3_path=request.build_s3_path,
            build_number=request.build_number,
            environment=request.environment,
            service_config=request.service_config,
        )
        return DeployResponse(
            success=result.success,
            deployment_id=result.deployment_id,
            build_number=result.build_number,
            cloud_provider=result.cloud_provider,
            service_name=result.service_name,
            cluster_name=result.cluster_name,
            task_definition=result.task_definition,
            image_uri=result.image_uri,
            app_url=result.app_url,
            status=result.status,
            health_check=result.health_check,
            message=result.message,
            timestamp=result.timestamp,
        )
    except Exception as e:
        print(f"Deploy error: {e}")
        return DeployResponse(success=False, error=str(e))


@app.get("/api/builds/{build_path:path}/presigned")
async def get_build_presigned_url(build_path: str, expiry: int = 3600):
    """Generate a presigned S3 URL for a specific build directory listing.

    Returns presigned download URLs for every file in the given S3 prefix,
    allowing the user to browse or download all generated build artefacts.
    """
    if builder_service is None:
        raise HTTPException(status_code=503, detail="Builder service not initialized.")
    if expiry < 60 or expiry > 86400:
        raise HTTPException(status_code=422, detail="expiry must be between 60 and 86400 seconds")

    urls = builder_service.get_presigned_urls_for_build(build_path, expiry_seconds=expiry)
    if not urls:
        raise HTTPException(status_code=404, detail=f"No build artefacts found at prefix: {build_path}")
    return {"build_path": build_path, "expiry_seconds": expiry, "files": urls}


@app.get("/api/deploy/{deployment_id}/status", response_model=DeployResponse)
async def deployment_status(deployment_id: str):
    """Check the status of a running deployment."""
    if deployer_service is None:
        raise HTTPException(status_code=503, detail="Deployer service not initialized.")

    result = deployer_service.get_status(deployment_id)
    return DeployResponse(
        success=result.success,
        deployment_id=result.deployment_id,
        build_number=result.build_number,
        cloud_provider=result.cloud_provider,
        service_name=result.service_name,
        cluster_name=result.cluster_name,
        task_definition=result.task_definition,
        app_url=result.app_url,
        status=result.status,
        health_check=result.health_check,
        message=result.message,
        timestamp=result.timestamp,
    )


@app.post("/api/deploy/rollback", response_model=DeployResponse)
async def rollback_deployment(
    service_name: str = Form(""),
    cluster_name: str = Form(""),
):
    """Rollback to the previous stable deployment."""
    if deployer_service is None:
        raise HTTPException(status_code=503, detail="Deployer service not initialized.")

    result = deployer_service.rollback(service_name, cluster_name)
    return DeployResponse(
        success=result.success,
        deployment_id=result.deployment_id,
        build_number=result.build_number,
        cloud_provider=result.cloud_provider,
        service_name=result.service_name,
        cluster_name=result.cluster_name,
        task_definition=result.task_definition,
        status=result.status,
        message=result.message,
        timestamp=result.timestamp,
    )


def build_extra_instructions(**kwargs) -> str:
    """Build a combined instructions string from non-empty optional fields."""
    labels = {
        "deliverable": "Deliverable / Artifact Type",
        "methodology": "Methodology / Framework",
        "industry": "Industry / Domain",
        "constraints": "Constraints",
        "target_audience": "Target Audience",
        "input_type": "Input Type",
    }
    lines = []
    for key, label in labels.items():
        val = (kwargs.get(key) or "").strip()
        if val:
            lines.append(f"- {label}: {val}")
    return "\n".join(lines)


async def extract_file_context(files: List[UploadFile]) -> Tuple[str, int]:
    """Read uploaded files and build a combined text context string."""
    if not files:
        return "", 0
    
    parts = []
    count = 0
    
    for f in files[:MAX_FILES]:
        if not f.filename:
            continue
        
        ext = Path(f.filename).suffix.lower()
        if ext not in SUPPORTED_EXTENSIONS:
            parts.append(f"--- {f.filename} (skipped: unsupported type, use .txt .md .xlsx .docx .pdf) ---")
            continue
        
        raw = await f.read()
        
        if len(raw) > MAX_FILE_SIZE:
            parts.append(f"--- {f.filename} (skipped: exceeds {MAX_FILE_SIZE // (1024*1024)}MB limit) ---")
            continue
        
        try:
            if ext in (".txt", ".md"):
                text = raw.decode("utf-8", errors="replace")
            elif ext == ".xlsx":
                text = parse_xlsx(raw)
            elif ext == ".docx":
                text = parse_docx(raw)
            elif ext == ".pdf":
                text = parse_pdf(raw)
            else:
                text = raw.decode("utf-8", errors="replace")
        except Exception as e:
            parts.append(f"--- {f.filename} (error reading: {e}) ---")
            continue
        
        if text.strip():
            parts.append(f"--- File: {f.filename} ---\n{text.strip()}")
            count += 1
    
    return "\n\n".join(parts), count


def parse_xlsx(raw: bytes) -> str:
    """Parse .xlsx to CSV-like text."""
    import openpyxl
    wb = openpyxl.load_workbook(io.BytesIO(raw), read_only=True, data_only=True)
    output = []
    for sheet_name in wb.sheetnames:
        ws = wb[sheet_name]
        rows = []
        for row in ws.iter_rows(values_only=True):
            rows.append([str(cell) if cell is not None else "" for cell in row])
        if rows:
            if len(wb.sheetnames) > 1:
                output.append(f"[Sheet: {sheet_name}]")
            writer = io.StringIO()
            csv.writer(writer).writerows(rows)
            output.append(writer.getvalue().strip())
    wb.close()
    return "\n\n".join(output)


def parse_docx(raw: bytes) -> str:
    """Parse .docx to plain text."""
    import docx
    doc = docx.Document(io.BytesIO(raw))
    paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
    
    for table in doc.tables:
        rows = []
        for row in table.rows:
            rows.append(" | ".join(cell.text.strip() for cell in row.cells))
        if rows:
            paragraphs.append("\n".join(rows))
    
    return "\n\n".join(paragraphs)


def parse_pdf(raw: bytes) -> str:
    """Parse .pdf to plain text."""
    import pypdf
    reader = pypdf.PdfReader(io.BytesIO(raw))
    pages = []
    for page in reader.pages:
        text = page.extract_text()
        if text and text.strip():
            pages.append(text.strip())
    return "\n\n".join(pages)


def extract_html_content(response: str) -> str:
    """Extract HTML content from response, removing metadata tags and markdown formatting."""
    content = re.sub(r'<metadata>.*?</metadata>', '', response, flags=re.DOTALL)
    content = re.sub(r'```html\s*', '', content, flags=re.IGNORECASE)
    content = re.sub(r'```\s*', '', content)
    
    html_start = re.search(r'<(!DOCTYPE|html|div|table|section|article|header|main|body)', content, re.IGNORECASE)
    if html_start:
        content = content[html_start.start():]
    
    return content.strip()


def clean_markdown(response: str) -> str:
    """Clean markdown response — strip code block wrappers if LLM added them."""
    content = re.sub(r'^```markdown\s*', '', response, flags=re.IGNORECASE)
    content = re.sub(r'^```md\s*', '', content, flags=re.IGNORECASE)
    content = re.sub(r'```\s*$', '', content)
    return content.strip()


if __name__ == "__main__":
    import uvicorn
    print("\n" + "="*70)
    print("   Agent - FastAPI Backend")
    print("="*70 + "\n")
    print("Server starting on http://localhost:8000")
    print("\nAvailable Interfaces:")
    print("   Agent Console:     http://localhost:8000/")
    print("\nAPI Documentation:")
    print("   Swagger UI:        http://localhost:8000/docs")
    print("   ReDoc:             http://localhost:8000/redoc")
    print("\nAPI Endpoints:")
    print("   GET  /api/health")
    print("   GET  /api/agents")
    print("   POST /api/query     (multipart: query + optional files, agent_type, output_format,")
    print("                        deliverable, methodology, industry, constraints, target_audience, input_type)")
    print("   POST /api/build     (JSON: product_requirements, project_name)")
    print("   POST /api/deploy    (JSON: build_s3_path, build_number, environment, cloud_provider)")
    print("   GET  /api/deploy/{deployment_id}/status")
    print("   POST /api/deploy/rollback")
    print("   GET  /api/builds")
    print("\nPress Ctrl+C to stop\n")
    
    uvicorn.run(
        app, 
        host="0.0.0.0", 
        port=8000,
        timeout_keep_alive=Config.UVICORN_TIMEOUT_KEEP_ALIVE,
    )
