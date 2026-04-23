#
# migrate-to-ecs.ps1
# Migrates Kubernetes agent deployments from jegapoc namespace to AWS ECS (Fargate).
#
# Prerequisites:
#   - AWS CLI v2 installed and configured
#   - Appropriate IAM permissions for ECS, IAM, EC2, CloudWatch Logs, Secrets Manager
#
# Usage:
#   .\migrate-to-ecs.ps1
#

$ErrorActionPreference = "Stop"

# ============================================================
# CONFIGURATION — Update these values for your environment
# ============================================================
$AWS_REGION       = "us-east-1"
$CLUSTER_NAME     = "jegapoc-cluster"
$ECR_IMAGE        = "787673060237.dkr.ecr.us-east-1.amazonaws.com/riai-integrationhub/agent:jegaagent"
$LOG_GROUP        = "/ecs/jegapoc"
$CONTAINER_PORT   = 8000

# Networking — replace with your actual VPC resources
$VPC_ID           = "vpc-0c6323964db924598"
$SUBNETS          = "subnet-00a8fc6c4a1ea4836,subnet-03e1f25664ba77be9"
$SECURITY_GROUP   = "sg-018bfaf078a4349d0"

# Secrets Manager ARN that holds the equivalent of K8s secret "agent-env"
$SECRETS_MANAGER_ARN = ""  # e.g. arn:aws:secretsmanager:us-east-1:787673060237:secret:jegapoc/agent-env-XXXXXX

# IAM Role names (will be created if they don't exist)
$EXECUTION_ROLE_NAME = "ecsTaskExecutionRole-jegapoc"
$TASK_ROLE_NAME      = "ecsTaskRole-jegapoc"

# Agent definitions: Name, AgentType, CPU (units), Memory (MiB)
# K8s: requests 1 CPU / 2Gi, limits 2 CPU / 4Gi -> ECS Fargate: 2048 CPU (2 vCPU), 4096 MiB
$AGENTS = @(
    @{ Name = "agent-ui-developer";      AgentType = "ui_developer";      CPU = "2048"; Memory = "4096" },
    @{ Name = "agent-developer";         AgentType = "developer";         CPU = "2048"; Memory = "4096" },
    @{ Name = "agent-tester";            AgentType = "tester";            CPU = "2048"; Memory = "4096" },
    @{ Name = "agent-business-analyst";  AgentType = "business_analyst";  CPU = "2048"; Memory = "4096" },
    @{ Name = "agent-architect";         AgentType = "architect";         CPU = "2048"; Memory = "4096" },
    @{ Name = "agent-scrum-master";      AgentType = "scrum_master";      CPU = "2048"; Memory = "4096" },
    @{ Name = "agent-ux-expert";         AgentType = "ux_expert";         CPU = "2048"; Memory = "4096" }
)

# Global role ARNs (populated during execution)
$script:EXECUTION_ROLE_ARN = ""
$script:TASK_ROLE_ARN = ""

# ============================================================
# HELPER FUNCTIONS
# ============================================================
function Write-Log {
    param([string]$Message)
    Write-Host ""
    Write-Host "=============================="
    Write-Host "[$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')] $Message"
    Write-Host "=============================="
}

function Test-Prerequisites {
    Write-Log "Checking prerequisites"

    $awsCli = Get-Command aws -ErrorAction SilentlyContinue
    if (-not $awsCli) {
        Write-Host "ERROR: AWS CLI is not installed. Please install it first." -ForegroundColor Red
        exit 1
    }

    if ([string]::IsNullOrWhiteSpace($VPC_ID) -or [string]::IsNullOrWhiteSpace($SUBNETS) -or [string]::IsNullOrWhiteSpace($SECURITY_GROUP)) {
        Write-Host "ERROR: VPC_ID, SUBNETS, and SECURITY_GROUP must be set." -ForegroundColor Red
        Write-Host "       Edit this script and fill in the networking section."
        exit 1
    }

    if ([string]::IsNullOrWhiteSpace($SECRETS_MANAGER_ARN)) {
        Write-Host "WARNING: SECRETS_MANAGER_ARN is not set." -ForegroundColor Yellow
        Write-Host "         Agents will NOT receive environment secrets from 'agent-env'."
        Write-Host "         Set it later and update the task definitions."
    }

    Write-Host "All prerequisites OK." -ForegroundColor Green
}

# ============================================================
# STEP 1: Create CloudWatch Log Group
# ============================================================
function New-LogGroup {
    Write-Log "Creating CloudWatch Log Group: $LOG_GROUP"

    $existing = aws logs describe-log-groups `
        --log-group-name-prefix $LOG_GROUP `
        --region $AWS_REGION `
        --query "logGroups[?logGroupName=='$LOG_GROUP'].logGroupName" `
        --output text 2>$null

    if ($existing -eq $LOG_GROUP) {
        Write-Host "Log group $LOG_GROUP already exists. Skipping."
    }
    else {
        aws logs create-log-group `
            --log-group-name $LOG_GROUP `
            --region $AWS_REGION
        Write-Host "Log group $LOG_GROUP created." -ForegroundColor Green
    }
}

# ============================================================
# STEP 2: Create IAM Roles
# ============================================================
function New-IAMRoles {
    Write-Log "Creating IAM Roles"

    $assumeRolePolicy = @'
{
    "Version": "2012-10-17",
    "Statement": [{
        "Effect": "Allow",
        "Principal": { "Service": "ecs-tasks.amazonaws.com" },
        "Action": "sts:AssumeRole"
    }]
}
'@

    $secretsPolicy = @'
{
    "Version": "2012-10-17",
    "Statement": [{
        "Effect": "Allow",
        "Action": [
            "secretsmanager:GetSecretValue"
        ],
        "Resource": "*"
    }]
}
'@

    # --- ECS Task Execution Role ---
    $roleExists = $false
    try {
        aws iam get-role --role-name $EXECUTION_ROLE_NAME 2>$null | Out-Null
        $roleExists = $true
    } catch { }

    # Also check via exit code
    if (-not $roleExists) {
        aws iam get-role --role-name $EXECUTION_ROLE_NAME 2>$null | Out-Null
        if ($LASTEXITCODE -eq 0) { $roleExists = $true }
    }

    if ($roleExists) {
        Write-Host "Execution role $EXECUTION_ROLE_NAME already exists."
    }
    else {
        Write-Host "Creating ECS Task Execution Role: $EXECUTION_ROLE_NAME"

        $policyFile = Join-Path $env:TEMP "assume-role-policy.json"
        $assumeRolePolicy | Out-File -FilePath $policyFile -Encoding utf8 -Force

        aws iam create-role `
            --role-name $EXECUTION_ROLE_NAME `
            --assume-role-policy-document "file://$policyFile"

        aws iam attach-role-policy `
            --role-name $EXECUTION_ROLE_NAME `
            --policy-arn "arn:aws:iam::aws:policy/service-role/AmazonECSTaskExecutionRolePolicy"

        $secretsPolicyFile = Join-Path $env:TEMP "secrets-policy.json"
        $secretsPolicy | Out-File -FilePath $secretsPolicyFile -Encoding utf8 -Force

        aws iam put-role-policy `
            --role-name $EXECUTION_ROLE_NAME `
            --policy-name "SecretsManagerAccess" `
            --policy-document "file://$secretsPolicyFile"

        Write-Host "Execution role created and policies attached." -ForegroundColor Green
    }

    $script:EXECUTION_ROLE_ARN = (aws iam get-role --role-name $EXECUTION_ROLE_NAME --query "Role.Arn" --output text).Trim()
    Write-Host "Execution Role ARN: $script:EXECUTION_ROLE_ARN"

    # --- ECS Task Role ---
    $taskRoleExists = $false
    aws iam get-role --role-name $TASK_ROLE_NAME 2>$null | Out-Null
    if ($LASTEXITCODE -eq 0) { $taskRoleExists = $true }

    if ($taskRoleExists) {
        Write-Host "Task role $TASK_ROLE_NAME already exists."
    }
    else {
        Write-Host "Creating ECS Task Role: $TASK_ROLE_NAME"

        $policyFile = Join-Path $env:TEMP "assume-role-policy.json"
        $assumeRolePolicy | Out-File -FilePath $policyFile -Encoding utf8 -Force

        aws iam create-role `
            --role-name $TASK_ROLE_NAME `
            --assume-role-policy-document "file://$policyFile"

        Write-Host "Task role created." -ForegroundColor Green
    }

    $script:TASK_ROLE_ARN = (aws iam get-role --role-name $TASK_ROLE_NAME --query "Role.Arn" --output text).Trim()
    Write-Host "Task Role ARN: $script:TASK_ROLE_ARN"
}

# ============================================================
# STEP 3: Create ECS Cluster
# ============================================================
function New-ECSCluster {
    Write-Log "Creating ECS Cluster: $CLUSTER_NAME"

    $existing = aws ecs describe-clusters `
        --clusters $CLUSTER_NAME `
        --region $AWS_REGION `
        --query "clusters[?clusterName=='$CLUSTER_NAME' && status=='ACTIVE'].clusterName" `
        --output text 2>$null

    if ($existing -eq $CLUSTER_NAME) {
        Write-Host "Cluster $CLUSTER_NAME already exists and is ACTIVE."
    }
    else {
        aws ecs create-cluster `
            --cluster-name $CLUSTER_NAME `
            --capacity-providers FARGATE `
            --default-capacity-provider-strategy capacityProvider=FARGATE,weight=1 `
            --region $AWS_REGION
        Write-Host "Cluster $CLUSTER_NAME created." -ForegroundColor Green
    }
}

# ============================================================
# STEP 4: Register Task Definitions
# ============================================================
function Register-TaskDefinition {
    param(
        [string]$ServiceName,
        [string]$AgentType,
        [string]$CPU,
        [string]$Memory
    )

    Write-Host "  Registering task definition: $ServiceName (AGENT_TYPE=$AgentType)"

    # Build container definition
    $containerDef = @{
        name         = "agent"
        image        = $ECR_IMAGE
        essential    = $true
        portMappings = @(
            @{
                containerPort = $CONTAINER_PORT
                protocol      = "tcp"
            }
        )
        environment  = @(
            @{ name = "AGENT_TYPE";        value = $AgentType },
            @{ name = "UVICORN_LOG_LEVEL"; value = "debug" }
        )
        logConfiguration = @{
            logDriver = "awslogs"
            options   = @{
                "awslogs-group"         = $LOG_GROUP
                "awslogs-region"        = $AWS_REGION
                "awslogs-stream-prefix" = $ServiceName
            }
        }
        healthCheck = @{
            command     = @("CMD-SHELL", "curl -f http://localhost:$CONTAINER_PORT/health || exit 1")
            interval    = 30
            timeout     = 5
            retries     = 3
            startPeriod = 60
        }
    }

    # If Secrets Manager ARN is provided, add secrets
    if (-not [string]::IsNullOrWhiteSpace($SECRETS_MANAGER_ARN)) {
        $containerDef["secrets"] = @(
            @{ name = "AGENT_ENV_SECRETS"; valueFrom = $SECRETS_MANAGER_ARN }
        )
    }

    # Build full task definition
    $taskDef = @{
        family                  = $ServiceName
        networkMode             = "awsvpc"
        requiresCompatibilities = @("FARGATE")
        cpu                     = $CPU
        memory                  = $Memory
        executionRoleArn        = $script:EXECUTION_ROLE_ARN
        taskRoleArn             = $script:TASK_ROLE_ARN
        containerDefinitions    = @($containerDef)
    }

    $taskDefFile = Join-Path $env:TEMP "$ServiceName-task-def.json"
    $taskDef | ConvertTo-Json -Depth 10 | Out-File -FilePath $taskDefFile -Encoding utf8 -Force

    aws ecs register-task-definition `
        --cli-input-json "file://$taskDefFile" `
        --region $AWS_REGION | Out-Null

    if ($LASTEXITCODE -eq 0) {
        Write-Host "  [OK] Task definition registered: $ServiceName" -ForegroundColor Green
    }
    else {
        Write-Host "  [FAIL] Task definition registration failed: $ServiceName" -ForegroundColor Red
        exit 1
    }
}

# ============================================================
# STEP 5: Create ECS Services
# ============================================================
function New-ECSService {
    param([string]$ServiceName)

    Write-Host "  Creating ECS service: $ServiceName"

    $existingSvc = aws ecs describe-services `
        --cluster $CLUSTER_NAME `
        --services $ServiceName `
        --region $AWS_REGION `
        --query "services[?serviceName=='$ServiceName' && status=='ACTIVE'].serviceName" `
        --output text 2>$null

    if ($existingSvc -eq $ServiceName) {
        Write-Host "  Service $ServiceName already exists. Updating..."
        aws ecs update-service `
            --cluster $CLUSTER_NAME `
            --service $ServiceName `
            --task-definition $ServiceName `
            --desired-count 1 `
            --force-new-deployment `
            --region $AWS_REGION | Out-Null
        Write-Host "  [OK] Service updated: $ServiceName" -ForegroundColor Green
    }
    else {
        $networkConfig = "awsvpcConfiguration={subnets=[$SUBNETS],securityGroups=[$SECURITY_GROUP],assignPublicIp=ENABLED}"

        aws ecs create-service `
            --cluster $CLUSTER_NAME `
            --service-name $ServiceName `
            --task-definition $ServiceName `
            --desired-count 1 `
            --launch-type FARGATE `
            --network-configuration $networkConfig `
            --deployment-configuration "maximumPercent=200,minimumHealthyPercent=100" `
            --enable-execute-command `
            --region $AWS_REGION | Out-Null
        Write-Host "  [OK] Service created: $ServiceName" -ForegroundColor Green
    }
}

# ============================================================
# STEP 6: Service Discovery Guidance
# ============================================================
function Show-ServiceDiscoveryGuidance {
    Write-Log "Service Discovery (AWS Cloud Map) - Optional"
    Write-Host "To enable service-to-service communication (like K8s Services),"
    Write-Host "create a Cloud Map namespace and register services:"
    Write-Host ""
    Write-Host "  aws servicediscovery create-private-dns-namespace ``"
    Write-Host "    --name jegapoc.local ``"
    Write-Host "    --vpc $VPC_ID ``"
    Write-Host "    --region $AWS_REGION"
    Write-Host ""
    Write-Host "Then attach service discovery to each ECS service."
    Write-Host "Refer to: https://docs.aws.amazon.com/AmazonECS/latest/developerguide/service-discovery.html"
}

# ============================================================
# MAIN EXECUTION
# ============================================================
function Main {
    Write-Host ""
    Write-Host "===========================================================" -ForegroundColor Cyan
    Write-Host "   K8s -> ECS Migration Script for jegapoc Agents"          -ForegroundColor Cyan
    Write-Host "   Agents: 7 | Platform: AWS Fargate"                       -ForegroundColor Cyan
    Write-Host "===========================================================" -ForegroundColor Cyan

    Test-Prerequisites
    New-LogGroup
    New-IAMRoles
    New-ECSCluster

    # Register task definitions for all agents
    Write-Log "Registering Task Definitions"
    foreach ($agent in $AGENTS) {
        Register-TaskDefinition `
            -ServiceName $agent.Name `
            -AgentType $agent.AgentType `
            -CPU $agent.CPU `
            -Memory $agent.Memory
    }

    # Create ECS services for all agents
    Write-Log "Creating ECS Services"
    foreach ($agent in $AGENTS) {
        New-ECSService -ServiceName $agent.Name
    }

    Show-ServiceDiscoveryGuidance

    Write-Log "Migration Complete!"
    Write-Host ""
    Write-Host "Summary:" -ForegroundColor Green
    Write-Host "  Cluster:  $CLUSTER_NAME"
    Write-Host "  Region:   $AWS_REGION"
    Write-Host "  Services: $($AGENTS.Count) agents deployed"
    Write-Host ""
    Write-Host "-----------------------------------------------------------"
    Write-Host "  NEXT STEPS" -ForegroundColor Yellow
    Write-Host "-----------------------------------------------------------"
    Write-Host "  1. Verify services are running:"
    Write-Host "     aws ecs list-services --cluster $CLUSTER_NAME"
    Write-Host ""
    Write-Host "  2. Check task status:"
    Write-Host "     aws ecs list-tasks --cluster $CLUSTER_NAME"
    Write-Host ""
    Write-Host "  3. View logs:"
    Write-Host "     aws logs tail $LOG_GROUP --follow"
    Write-Host ""
    Write-Host "  4. (Optional) Set up an ALB for external access"
    Write-Host "  5. (Optional) Configure auto-scaling policies"
    Write-Host "  6. (Optional) Set up Cloud Map for service discovery"
    Write-Host "-----------------------------------------------------------"
}

Main
