#!/usr/bin/env pwsh
# ================================================================
# ECS Deployment Script - PowerShell
# ================================================================
# Usage:
#   Deploy:  .\deploy-ecs-v2.ps1 -Environment <env-name>
#   Delete:  .\deploy-ecs-v2.ps1 -Environment <env-name> -Action delete
# Example:
#   .\deploy-ecs-v2.ps1 -Environment dev01
#   .\deploy-ecs-v2.ps1 -Environment dev01 -Action delete
# ================================================================

param(
    [Parameter(Mandatory=$true)]
    [string]$Environment,

    [Parameter(Mandatory=$false)]
    [ValidateSet("deploy", "delete")]
    [string]$Action = "deploy"
)

$ErrorActionPreference = "Stop"

# ----------------------------------------------------------------
# Configuration Constants - UPDATE THESE
# ----------------------------------------------------------------
$AWS_REGION = "us-east-1"

# Resource Tags (Applied to ALL resources)
$TAG_AIRID = "POC"
$TAG_ENVIRONMENT = $Environment
$TAG_OWNER = "Shubham Kumar"
$TAG_PROJECT = "cognee"

# ECS Configuration (with environment prefix)
$CLUSTER_NAME = "$Environment-cognee-ecs-cluster"
$SERVICE_NAME = "$Environment-cognee-ecs-service"
$TASK_FAMILY = "$Environment-cognee-task"
$CONTAINER_NAME = "cognee-container"
$CONTAINER_IMAGE = "952787156724.dkr.ecr.us-east-1.amazonaws.com/reinvention-ai/cognee-upstream:9688bad7db1daa2b23d5e50e3b5840b02345f268"
$CONTAINER_PORT = 8091
$DESIRED_COUNT = 1
$CPU = "2048"
$MEMORY = "4096"


# ----------------------------------------------------------------
# Network Configuration (PROVIDE YOUR EXISTING VPC + SUBNETS)
# ----------------------------------------------------------------
# Tasks run in subnets that MUST be able to reach ECR + CloudWatch Logs
# (public subnets with an Internet Gateway route + assignPublicIp, or
# private subnets with a NAT gateway / ECR+Logs+S3 VPC endpoints).
$VPC_ID = "vpc-074144bea448a13f0"            # e.g. vpc-0123456789abcdef0
$PUBLIC_SUBNET_1 = "subnet-08e4d4adb71d1ac42"    # subnet for the ALB (AZ 1)
$PUBLIC_SUBNET_2 = "subnet-09ee535f33a04aede"    # subnet for the ALB (AZ 2)
$ECS_SUBNET_1 = "subnet-05ab47a2dbeb7f978"       # subnet for ECS tasks + EFS mount (AZ 1)
$ECS_SUBNET_2 = "subnet-0c31b2022c14eec2c"
    # subnet for ECS tasks + EFS mount (AZ 2)

# Security Group Names (with environment prefix)
$SECURITY_GROUP_NAME = "$Environment-cognee-ecs-sg"
$EFS_SECURITY_GROUP_NAME = "$Environment-cognee-efs-sg"
$ALB_SECURITY_GROUP_NAME = "$Environment-cognee-alb-sg"

# Extra security group(s) to attach to the ECS tasks (in addition to the
# script-managed ECS SG). Add IDs here, comma-separated.
$ADDITIONAL_SECURITY_GROUPS = @("sg-0024c14a727be9f0e")

# EFS Configuration
$EFS_FILE_SYSTEM_ID = ""
$EFS_NAME = "$Environment-cognee-efs"

# Load Balancer Configuration (with environment prefix)
$ALB_NAME = "$Environment-cognee-alb"
$TARGET_GROUP_NAME = "$Environment-cognee-tg"
$HEALTH_CHECK_PATH = "/health"
$ALB_CERTIFICATE_ARN = ""

# IAM Roles (with environment prefix)
$TASK_EXECUTION_ROLE_NAME = "$Environment-cognee-ecs-exec-role"
$TASK_ROLE_NAME = "$Environment-cognee-ecs-task-role"

# ----------------------------------------------------------------
# Helper Functions
# ----------------------------------------------------------------

function Write-Log {
    param([string]$Message)
    Write-Host "[$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')] $Message" -ForegroundColor Green
}

function Write-Info {
    param([string]$Message)
    Write-Host "[INFO] $Message" -ForegroundColor Cyan
}

function Write-Warning {
    param([string]$Message)
    Write-Host "[WARNING] $Message" -ForegroundColor Yellow
}

function Write-ErrorLog {
    param([string]$Message)
    Write-Host "[ERROR] $Message" -ForegroundColor Red
}

function Get-TagsArray {
    return @(
        @{Key="airid"; Value=$TAG_AIRID},
        @{Key="Environment"; Value=$TAG_ENVIRONMENT},
        @{Key="Owner"; Value=$TAG_OWNER},
        @{Key="Project"; Value=$TAG_PROJECT}
    )
}

function Get-TagsJson {
    $tags = Get-TagsArray
    return ($tags | ConvertTo-Json -Compress -Depth 10)
}

function Get-TagsKeyValue {
    return @(
        "Key=airid,Value=$TAG_AIRID",
        "Key=Environment,Value=$TAG_ENVIRONMENT",
        "Key=Owner,Value=$TAG_OWNER",
        "Key=Project,Value=$TAG_PROJECT"
    )
}

function Get-TagsKeyValueLower {
    return @(
        "key=airid,value=$TAG_AIRID",
        "key=Environment,value=$TAG_ENVIRONMENT",
        "key=Owner,value=$TAG_OWNER",
        "key=Project,value=$TAG_PROJECT"
    )
}

function Get-TagsJsonString {
    param([string]$ExtraName = "")
    
    $tags = @(
        @{Key="airid"; Value=$TAG_AIRID}
        @{Key="Environment"; Value=$TAG_ENVIRONMENT}
        @{Key="Owner"; Value=$TAG_OWNER}
        @{Key="Project"; Value=$TAG_PROJECT}
    )
    
    if ($ExtraName) {
        $tags += @{Key="Name"; Value=$ExtraName}
    }
    
    $tempFile = [System.IO.Path]::GetTempFileName()
    $jsonContent = $tags | ConvertTo-Json -Compress
    [System.IO.File]::WriteAllText($tempFile, $jsonContent)
    return "file://$tempFile"
}

function New-JsonTempFile {
    param([Parameter(Mandatory=$true)][string]$JsonContent)
    
    $tempFile = [System.IO.Path]::GetTempFileName()
    [System.IO.File]::WriteAllText($tempFile, $JsonContent)
    return "file://$tempFile"
}

function Test-Prerequisites {
    Write-Log "Checking prerequisites..."
    
    if (-not (Get-Command aws -ErrorAction SilentlyContinue)) {
        Write-ErrorLog "AWS CLI not installed"
        exit 1
    }
    
    try {
        $identity = aws sts get-caller-identity --output json | ConvertFrom-Json
        $script:AWS_ACCOUNT_ID = $identity.Account
        Write-Info "AWS Account: $AWS_ACCOUNT_ID"
    }
    catch {
        Write-ErrorLog "AWS credentials not configured"
        exit 1
    }
    
    try {
        aws ec2 describe-vpcs --vpc-ids $VPC_ID --region $AWS_REGION --output json | Out-Null
    }
    catch {
        Write-ErrorLog "VPC $VPC_ID not found"
        exit 1
    }
    
    foreach ($subnet in @($PUBLIC_SUBNET_1, $PUBLIC_SUBNET_2, $ECS_SUBNET_1, $ECS_SUBNET_2)) {
        if ($subnet) {
            try {
                aws ec2 describe-subnets --subnet-ids $subnet --region $AWS_REGION --output json | Out-Null
            }
            catch {
                Write-ErrorLog "Subnet $subnet not found"
                exit 1
            }
        }
    }
    
    Write-Log "Prerequisites check passed"
}

# ----------------------------------------------------------------
# 1. Environment Variables (plain values, embedded in task definition)
# ----------------------------------------------------------------

function Get-EnvironmentVariables {
    $apiKeyValue = 'sk-$lQNxQ2Mnf(s*{]kW5kAX2s0+{uZXd&>'
    
    $envVars = @(
        @{name="LITELLM_URL"; value="https://dev01.riai-le.accenture.com/litellm"},
        @{name="LITELLM_API_KEY"; value=$apiKeyValue},
        @{name="LLM_MODEL"; value="openai/bedrock-claude-sonnet-4-5"},
        @{name="EMBEDDING_MODEL"; value="openai/cohere.embed-multilingual-v3"},
        @{name="EMBEDDING_DIMENSIONS"; value="1024"},
        @{name="EMBEDDING_MAX_COMPLETION_TOKENS"; value="400"},
        @{name="LLM_PROVIDER"; value="openai"},
        @{name="LLM_ENDPOINT"; value="https://dev01.riai-le.accenture.com/litellm"},
        @{name="LLM_API_KEY"; value=$apiKeyValue},
        @{name="EMBEDDING_PROVIDER"; value="cohere"},
        @{name="EMBEDDING_ENDPOINT"; value="https://dev01.riai-le.accenture.com/litellm"},
        @{name="EMBEDDING_API_KEY"; value=$apiKeyValue},
        @{name="LITELLM_DROP_PARAMS"; value="True"},
        @{name="COGNEE_LOG_FILE"; value="false"},
        @{name="ENV"; value="local"},
        @{name="HTTP_API_HOST"; value="0.0.0.0"},
        @{name="HTTP_API_PORT"; value="8091"},
        @{name="ENABLE_BACKEND_ACCESS_CONTROL"; value="true"},
        @{name="CACHING"; value="false"},
        @{name="DATA_ROOT_DIRECTORY"; value="/mnt/efs/cognee/data"},
        @{name="SYSTEM_ROOT_DIRECTORY"; value="/mnt/efs/cognee/system"},
        @{name="CACHE_ROOT_DIRECTORY"; value="/mnt/efs/cognee/cache"},
        @{name="DB_PROVIDER"; value="postgres"},
        @{name="DB_HOST"; value="dev01-riai-sql.cluster-cinyaqqi8e17.us-east-1.rds.amazonaws.com"},
        @{name="DB_PORT"; value="5432"},
        @{name="DB_USERNAME"; value="cogneeuser"},
        @{name="DB_PASSWORD"; value="cognee1234"},
        @{name="DB_NAME"; value="cognee"},
        @{name="LLM_RATE_LIMIT_ENABLED"; value="true"},
        @{name="LLM_RATE_LIMIT_REQUESTS"; value="50"},
        @{name="LLM_RATE_LIMIT_INTERVAL"; value="60"},
        @{name="EMBEDDING_RATE_LIMIT_ENABLED"; value="true"},
        @{name="EMBEDDING_RATE_LIMIT_REQUESTS"; value="60"},
        @{name="EMBEDDING_RATE_LIMIT_INTERVAL"; value="60"},
        @{name="SUBPROCESS_CALL_TIMEOUT"; value="1800"},
        @{name="KUZU_BUFFER_POOL_SIZE"; value="2147483648"},
        @{name="SKIP_RELATIONAL_MIGRATIONS"; value="true"}

    )
    
    return $envVars
}

# ----------------------------------------------------------------
# 2. Create/Verify EFS File System
# ----------------------------------------------------------------

function New-EFSFileSystem {
    Write-Log "Setting up EFS file system..."
    
    try {
        $efsSgResult = aws ec2 describe-security-groups --filters "Name=group-name,Values=$EFS_SECURITY_GROUP_NAME" "Name=vpc-id,Values=$VPC_ID" --query 'SecurityGroups[0].GroupId' --output text --region $AWS_REGION 2>$null
        $script:EFS_SG_ID = $efsSgResult
    }
    catch {
        $script:EFS_SG_ID = $null
    }
    
    if (-not $EFS_SG_ID -or $EFS_SG_ID -eq "None") {
        Write-Info "Creating EFS security group..."
        
        $script:EFS_SG_ID = aws ec2 create-security-group --group-name $EFS_SECURITY_GROUP_NAME --description "Security group for $Environment Cognee EFS" --vpc-id $VPC_ID --query 'GroupId' --output text --region $AWS_REGION
        
        aws ec2 create-tags --resources $EFS_SG_ID --tags "Key=airid,Value=$TAG_AIRID" "Key=Environment,Value=$TAG_ENVIRONMENT" "Key=Owner,Value=$TAG_OWNER" "Key=Project,Value=$TAG_PROJECT" "Key=Name,Value=$EFS_SECURITY_GROUP_NAME" --region $AWS_REGION | Out-Null
    }
    
    Write-Info "EFS Security Group: $EFS_SG_ID"
    
    if (-not $script:EFS_FILE_SYSTEM_ID) {
        Write-Info "Creating EFS file system..."
        
        $tagsJson = Get-TagsJsonString -ExtraName $EFS_NAME
        
        $efsResult = aws efs create-file-system --performance-mode generalPurpose --throughput-mode bursting --encrypted --tags $tagsJson --region $AWS_REGION --output json | ConvertFrom-Json
        
        $script:EFS_FILE_SYSTEM_ID = $efsResult.FileSystemId
        
        Write-Info "Waiting for EFS file system to become available..."
        Start-Sleep -Seconds 10
    }
    else {
        Write-Info "Using existing EFS file system: $EFS_FILE_SYSTEM_ID"
    }
    
    Write-Info "EFS File System ID: $EFS_FILE_SYSTEM_ID"
    
    foreach ($subnet in @($ECS_SUBNET_1, $ECS_SUBNET_2)) {
        Write-Info "Creating/verifying EFS mount target in subnet $subnet..."
        try {
            aws efs create-mount-target --file-system-id $EFS_FILE_SYSTEM_ID --subnet-id $subnet --security-groups $EFS_SG_ID --region $AWS_REGION --output json | Out-Null
        }
        catch {
            Write-Info "Mount target already exists"
        }
    }
    
    Write-Log "EFS setup complete"
}

# ----------------------------------------------------------------
# 3. Create Security Groups
# ----------------------------------------------------------------

function New-SecurityGroups {
    Write-Log "Creating security groups..."
    
    try {
        $albSgResult = aws ec2 describe-security-groups --filters "Name=group-name,Values=$ALB_SECURITY_GROUP_NAME" "Name=vpc-id,Values=$VPC_ID" --query 'SecurityGroups[0].GroupId' --output text --region $AWS_REGION 2>$null
        $script:ALB_SG_ID = $albSgResult
    }
    catch {
        $script:ALB_SG_ID = $null
    }
    
    if (-not $ALB_SG_ID -or $ALB_SG_ID -eq "None") {
        Write-Info "Creating ALB security group..."
        
        $script:ALB_SG_ID = aws ec2 create-security-group --group-name $ALB_SECURITY_GROUP_NAME --description "Security group for $Environment Cognee ALB" --vpc-id $VPC_ID --query 'GroupId' --output text --region $AWS_REGION
        
        aws ec2 create-tags --resources $ALB_SG_ID --tags "Key=airid,Value=$TAG_AIRID" "Key=Environment,Value=$TAG_ENVIRONMENT" "Key=Owner,Value=$TAG_OWNER" "Key=Project,Value=$TAG_PROJECT" "Key=Name,Value=$ALB_SECURITY_GROUP_NAME" --region $AWS_REGION | Out-Null
        
        aws ec2 authorize-security-group-ingress --group-id $ALB_SG_ID --protocol tcp --port 80 --cidr 0.0.0.0/0 --region $AWS_REGION 2>$null | Out-Null
        
        if ($ALB_CERTIFICATE_ARN) {
            aws ec2 authorize-security-group-ingress --group-id $ALB_SG_ID --protocol tcp --port 443 --cidr 0.0.0.0/0 --region $AWS_REGION 2>$null | Out-Null
        }
    }
    
    Write-Info "ALB Security Group: $ALB_SG_ID"
    
    try {
        $ecsSgResult = aws ec2 describe-security-groups --filters "Name=group-name,Values=$SECURITY_GROUP_NAME" "Name=vpc-id,Values=$VPC_ID" --query 'SecurityGroups[0].GroupId' --output text --region $AWS_REGION 2>$null
        $script:ECS_SG_ID = $ecsSgResult
    }
    catch {
        $script:ECS_SG_ID = $null
    }
    
    if (-not $ECS_SG_ID -or $ECS_SG_ID -eq "None") {
        Write-Info "Creating ECS security group..."
        
        $script:ECS_SG_ID = aws ec2 create-security-group --group-name $SECURITY_GROUP_NAME --description "Security group for $Environment Cognee ECS tasks" --vpc-id $VPC_ID --query 'GroupId' --output text --region $AWS_REGION
        
        aws ec2 create-tags --resources $ECS_SG_ID --tags "Key=airid,Value=$TAG_AIRID" "Key=Environment,Value=$TAG_ENVIRONMENT" "Key=Owner,Value=$TAG_OWNER" "Key=Project,Value=$TAG_PROJECT" "Key=Name,Value=$SECURITY_GROUP_NAME" --region $AWS_REGION | Out-Null
    }
    
    Write-Info "ECS Security Group: $ECS_SG_ID"
    
    try {
        aws ec2 authorize-security-group-ingress --group-id $ECS_SG_ID --protocol tcp --port $CONTAINER_PORT --source-group $ALB_SG_ID --region $AWS_REGION 2>$null | Out-Null
    }
    catch {
        Write-Info "ALB to ECS rule already exists"
    }
    
    try {
        aws ec2 authorize-security-group-ingress --group-id $EFS_SG_ID --protocol tcp --port 2049 --source-group $ECS_SG_ID --region $AWS_REGION 2>$null | Out-Null
    }
    catch {
        Write-Info "ECS to EFS rule already exists"
    }
    
    Write-Log "Security groups configured"
}

# ----------------------------------------------------------------
# 4. Create IAM Roles
# ----------------------------------------------------------------

function New-IAMRoles {
    Write-Log "Creating IAM roles..."
    
    $tagsJson = Get-TagsJsonString
    
    $execInlinePolicy = @{
        Version = "2012-10-17"
        Statement = @(
            @{
                Effect = "Allow"
                Action = @(
                    "logs:CreateLogGroup",
                    "logs:CreateLogStream",
                    "logs:PutLogEvents",
                    "logs:DescribeLogGroups",
                    "logs:DescribeLogStreams"
                )
                Resource = "*"
            }
        )
    } | ConvertTo-Json -Depth 10 -Compress
    
    try {
        aws iam get-role --role-name $TASK_EXECUTION_ROLE_NAME --region $AWS_REGION 2>$null | Out-Null
        Write-Info "Task execution role already exists"
    }
    catch {
        Write-Info "Creating task execution role..."
        
        $assumeRolePolicy = @{
            Version = "2012-10-17"
            Statement = @(
                @{
                    Effect = "Allow"
                    Principal = @{ Service = "ecs-tasks.amazonaws.com" }
                    Action = "sts:AssumeRole"
                }
            )
        } | ConvertTo-Json -Depth 10 -Compress
        $assumeRolePolicyFile = New-JsonTempFile -JsonContent $assumeRolePolicy
        
        aws iam create-role --role-name $TASK_EXECUTION_ROLE_NAME --assume-role-policy-document $assumeRolePolicyFile --tags $tagsJson --region $AWS_REGION | Out-Null
        
        aws iam attach-role-policy --role-name $TASK_EXECUTION_ROLE_NAME --policy-arn "arn:aws:iam::aws:policy/service-role/AmazonECSTaskExecutionRolePolicy" --region $AWS_REGION
    }
    
    Write-Info "Applying inline policy (CloudWatch Logs) to execution role..."
    $execInlinePolicyFile = New-JsonTempFile -JsonContent $execInlinePolicy
    aws iam put-role-policy --role-name $TASK_EXECUTION_ROLE_NAME --policy-name "CloudWatchLogsAccess" --policy-document $execInlinePolicyFile --region $AWS_REGION | Out-Null
    
    try {
        aws iam get-role --role-name $TASK_ROLE_NAME --region $AWS_REGION 2>$null | Out-Null
        Write-Info "Task role already exists"
    }
    catch {
        Write-Info "Creating task role..."
        
        $assumeRolePolicy = @{
            Version = "2012-10-17"
            Statement = @(
                @{
                    Effect = "Allow"
                    Principal = @{ Service = "ecs-tasks.amazonaws.com" }
                    Action = "sts:AssumeRole"
                }
            )
        } | ConvertTo-Json -Depth 10 -Compress
        $assumeRolePolicyFile = New-JsonTempFile -JsonContent $assumeRolePolicy
        
        aws iam create-role --role-name $TASK_ROLE_NAME --assume-role-policy-document $assumeRolePolicyFile --tags $tagsJson --region $AWS_REGION | Out-Null
        
        $efsPolicy = @{
            Version = "2012-10-17"
            Statement = @(
                @{
                    Effect = "Allow"
                    Action = @(
                        "elasticfilesystem:ClientMount",
                        "elasticfilesystem:ClientWrite",
                        "elasticfilesystem:DescribeFileSystems"
                    )
                    Resource = "*"
                }
            )
        } | ConvertTo-Json -Depth 10 -Compress
        $efsPolicyFile = New-JsonTempFile -JsonContent $efsPolicy
        
        aws iam put-role-policy --role-name $TASK_ROLE_NAME --policy-name "EFSAccess" --policy-document $efsPolicyFile --region $AWS_REGION | Out-Null
    }
    
    $script:TASK_EXECUTION_ROLE_ARN = "arn:aws:iam::${AWS_ACCOUNT_ID}:role/${TASK_EXECUTION_ROLE_NAME}"
    $script:TASK_ROLE_ARN = "arn:aws:iam::${AWS_ACCOUNT_ID}:role/${TASK_ROLE_NAME}"
    
    Write-Log "IAM roles configured"
}

# ----------------------------------------------------------------
# 5. Create Application Load Balancer
# ----------------------------------------------------------------

function New-ApplicationLoadBalancer {
    Write-Log "Creating Application Load Balancer..."
    
    $tagsJson = Get-TagsJsonString -ExtraName $ALB_NAME
    
    try {
        $albResult = aws elbv2 describe-load-balancers --names $ALB_NAME --query 'LoadBalancers[0].LoadBalancerArn' --output text --region $AWS_REGION 2>$null
        $script:ALB_ARN = $albResult
    }
    catch {
        $script:ALB_ARN = $null
    }
    
    if (-not $ALB_ARN -or $ALB_ARN -eq "None") {
        Write-Info "Creating new ALB in public subnets..."
        $albResult = aws elbv2 create-load-balancer --name $ALB_NAME --subnets $PUBLIC_SUBNET_1 $PUBLIC_SUBNET_2 --security-groups $ALB_SG_ID --scheme internet-facing --type application --ip-address-type ipv4 --tags $tagsJson --region $AWS_REGION --output json | ConvertFrom-Json
        
        $script:ALB_ARN = $albResult.LoadBalancers[0].LoadBalancerArn
        
        Write-Info "Waiting for ALB to become active..."
        Start-Sleep -Seconds 30
    }
    else {
        Write-Info "Using existing ALB"
    }
    
    $albInfo = aws elbv2 describe-load-balancers --load-balancer-arns $ALB_ARN --query 'LoadBalancers[0].DNSName' --output text --region $AWS_REGION
    
    $script:ALB_DNS = $albInfo
    Write-Info "ALB DNS: $ALB_DNS"
    Write-Log "ALB configured"
}

# ----------------------------------------------------------------
# 6. Create Target Group
# ----------------------------------------------------------------

function New-TargetGroup {
    Write-Log "Creating Target Group..."
    
    $tagsJson = Get-TagsJsonString -ExtraName $TARGET_GROUP_NAME
    
    try {
        $tgResult = aws elbv2 describe-target-groups --names $TARGET_GROUP_NAME --query 'TargetGroups[0].TargetGroupArn' --output text --region $AWS_REGION 2>$null
        $script:TG_ARN = $tgResult
    }
    catch {
        $script:TG_ARN = $null
    }
    
    if (-not $TG_ARN -or $TG_ARN -eq "None") {
        Write-Info "Creating new target group..."
        $matcherFile = New-JsonTempFile -JsonContent '{"HttpCode":"200,301,302"}'
        $tgResult = aws elbv2 create-target-group --name $TARGET_GROUP_NAME --protocol HTTP --port $CONTAINER_PORT --vpc-id $VPC_ID --target-type ip --health-check-enabled --health-check-path $HEALTH_CHECK_PATH --health-check-interval-seconds 30 --health-check-timeout-seconds 5 --healthy-threshold-count 2 --unhealthy-threshold-count 3 --matcher $matcherFile --tags $tagsJson --region $AWS_REGION --output json | ConvertFrom-Json
        
        $script:TG_ARN = $tgResult.TargetGroups[0].TargetGroupArn
    }
    else {
        Write-Info "Using existing target group"
    }
    
    Write-Log "Target Group configured"
}

# ----------------------------------------------------------------
# 7. Create ALB Listener
# ----------------------------------------------------------------

function New-Listener {
    Write-Log "Creating ALB listener..."
    
    try {
        $listenerResult = aws elbv2 describe-listeners --load-balancer-arn $ALB_ARN --query 'Listeners[0].ListenerArn' --output text --region $AWS_REGION 2>$null
        $script:LISTENER_ARN = $listenerResult
    }
    catch {
        $script:LISTENER_ARN = $null
    }
    
    if (-not $LISTENER_ARN -or $LISTENER_ARN -eq "None") {
        if ($ALB_CERTIFICATE_ARN) {
            Write-Info "Creating HTTPS listener..."
            $listenerResult = aws elbv2 create-listener --load-balancer-arn $ALB_ARN --protocol HTTPS --port 443 --certificates CertificateArn=$ALB_CERTIFICATE_ARN --default-actions "Type=forward,TargetGroupArn=$TG_ARN" --region $AWS_REGION --output json | ConvertFrom-Json
            
            $script:LISTENER_ARN = $listenerResult.Listeners[0].ListenerArn
            
            aws elbv2 create-listener --load-balancer-arn $ALB_ARN --protocol HTTP --port 80 --default-actions 'Type=redirect,RedirectConfig={Protocol=HTTPS,Port=443,StatusCode=HTTP_301}' --region $AWS_REGION | Out-Null
        }
        else {
            Write-Info "Creating HTTP listener..."
            $listenerResult = aws elbv2 create-listener --load-balancer-arn $ALB_ARN --protocol HTTP --port 80 --default-actions "Type=forward,TargetGroupArn=$TG_ARN" --region $AWS_REGION --output json | ConvertFrom-Json
            
            $script:LISTENER_ARN = $listenerResult.Listeners[0].ListenerArn
        }
    }
    else {
        Write-Info "Listener already exists"
    }
    
    Write-Log "Listener configured"
}

# ----------------------------------------------------------------
# 8. Create ECS Cluster
# ----------------------------------------------------------------

function New-ECSCluster {
    Write-Log "Creating ECS cluster..."
    
    $tags = Get-TagsKeyValueLower
    
    try {
        $clusterResult = aws ecs describe-clusters --clusters $CLUSTER_NAME --query 'clusters[0].status' --output text --region $AWS_REGION 2>$null
        
        if ($clusterResult -eq "ACTIVE") {
            Write-Info "Cluster already exists"
            return
        }
    }
    catch {
    }
    
    Write-Info "Creating new ECS cluster..."
    aws ecs create-cluster --cluster-name $CLUSTER_NAME --capacity-providers FARGATE FARGATE_SPOT --default-capacity-provider-strategy capacityProvider=FARGATE,weight=1 --tags $tags --region $AWS_REGION | Out-Null
    
    Write-Log "ECS Cluster: $CLUSTER_NAME"
}

# ----------------------------------------------------------------
# 9. Register ECS Task Definition
# ----------------------------------------------------------------

function Register-TaskDefinition {
    Write-Log "Registering ECS task definition..."
    
    $envVars = Get-EnvironmentVariables
    
    $environment = $envVars | ForEach-Object {
        @{
            name = $_.name
            value = [string]$_.value
        }
    }
    
    $healthCheckCmd = "curl -f http://localhost:$CONTAINER_PORT/health"
    
    $taskDef = @{
        family = $TASK_FAMILY
        networkMode = "awsvpc"
        requiresCompatibilities = @("FARGATE")
        cpu = $CPU
        memory = $MEMORY
        executionRoleArn = $TASK_EXECUTION_ROLE_ARN
        taskRoleArn = $TASK_ROLE_ARN
        containerDefinitions = @(
            @{
                name = $CONTAINER_NAME
                image = $CONTAINER_IMAGE
                essential = $true
                portMappings = @(
                    @{
                        containerPort = [int]$CONTAINER_PORT
                        protocol = "tcp"
                    }
                )
                environment = $environment
                mountPoints = @(
                    @{
                        sourceVolume = "efs-storage"
                        containerPath = "/mnt/efs"
                        readOnly = $false
                    }
                )
                logConfiguration = @{
                    logDriver = "awslogs"
                    options = @{
                        "awslogs-group" = "/ecs/$TASK_FAMILY"
                        "awslogs-region" = $AWS_REGION
                        "awslogs-stream-prefix" = "ecs"
                        "awslogs-create-group" = "true"
                    }
                }
                healthCheck = @{
                    command = @("CMD-SHELL", $healthCheckCmd)
                    interval = 30
                    timeout = 10
                    retries = 3
                    startPeriod = 60
                }
            }
        )
        volumes = @(
            @{
                name = "efs-storage"
                efsVolumeConfiguration = @{
                    fileSystemId = $EFS_FILE_SYSTEM_ID
                    transitEncryption = "ENABLED"
                    authorizationConfig = @{
                        iam = "ENABLED"
                    }
                }
            }
        )
    }
    
    $taskDefJson = $taskDef | ConvertTo-Json -Depth 10 -Compress
    $taskDefFile = New-JsonTempFile -JsonContent $taskDefJson
    
    $taskDefResult = aws ecs register-task-definition --cli-input-json $taskDefFile --region $AWS_REGION --output json | ConvertFrom-Json
    
    $script:TASK_DEF_ARN = $taskDefResult.taskDefinition.taskDefinitionArn
    
    Write-Log "Task Definition registered"
}

# ----------------------------------------------------------------
# 10. Create/Update ECS Service
# ----------------------------------------------------------------

function New-ECSService {
    Write-Log "Creating/updating ECS service..."
    
    $tags = Get-TagsKeyValueLower
    
    # Combine the managed ECS SG with any additional security groups
    $sgList = @($ECS_SG_ID) + $ADDITIONAL_SECURITY_GROUPS | Where-Object { $_ } | Select-Object -Unique
    $sgIds = $sgList -join ","
    Write-Info "Task security groups: $sgIds"
    
    try {
        $serviceResult = aws ecs describe-services --cluster $CLUSTER_NAME --services $SERVICE_NAME --query 'services[0].status' --output text --region $AWS_REGION 2>$null
        $serviceExists = ($serviceResult -eq "ACTIVE")
    }
    catch {
        $serviceExists = $false
    }
    
    if (-not $serviceExists) {
        Write-Info "Creating new ECS service..."
        aws ecs create-service --cluster $CLUSTER_NAME --service-name $SERVICE_NAME --task-definition $TASK_FAMILY --desired-count $DESIRED_COUNT --launch-type FARGATE --platform-version LATEST --network-configuration "awsvpcConfiguration={subnets=[$ECS_SUBNET_1,$ECS_SUBNET_2],securityGroups=[$sgIds],assignPublicIp=ENABLED}" --load-balancers "targetGroupArn=$TG_ARN,containerName=$CONTAINER_NAME,containerPort=$CONTAINER_PORT" --health-check-grace-period-seconds 120 --tags $tags --region $AWS_REGION | Out-Null
        
        Write-Info "Waiting for service to become stable (this may take a few minutes)..."
        Start-Sleep -Seconds 60
    }
    else {
        Write-Info "Updating existing ECS service..."
        aws ecs update-service --cluster $CLUSTER_NAME --service $SERVICE_NAME --task-definition $TASK_FAMILY --desired-count $DESIRED_COUNT --network-configuration "awsvpcConfiguration={subnets=[$ECS_SUBNET_1,$ECS_SUBNET_2],securityGroups=[$sgIds],assignPublicIp=ENABLED}" --force-new-deployment --region $AWS_REGION | Out-Null
        
        Write-Info "Waiting for service to stabilize..."
        Start-Sleep -Seconds 60
    }
    
    Write-Log "ECS Service deployed"
}

# ----------------------------------------------------------------
# Teardown Helpers
# ----------------------------------------------------------------

function Remove-SecurityGroupByName {
    param([string]$GroupName)
    $ErrorActionPreference = "Continue"

    $sgId = aws ec2 describe-security-groups --filters "Name=group-name,Values=$GroupName" "Name=vpc-id,Values=$VPC_ID" --query 'SecurityGroups[0].GroupId' --output text --region $AWS_REGION 2>$null
    if (-not $sgId -or $sgId -eq "None") {
        Write-Info "Security group $GroupName not found"
        return
    }

    # ENIs from ALB / tasks / mount targets can take time to detach, so retry.
    for ($i = 1; $i -le 6; $i++) {
        aws ec2 delete-security-group --group-id $sgId --region $AWS_REGION 2>$null
        if ($LASTEXITCODE -eq 0) {
            Write-Info "Deleted security group $GroupName ($sgId)"
            return
        }
        Write-Info "Waiting for dependencies to clear for $GroupName (attempt $i/6)..."
        Start-Sleep -Seconds 15
    }
    Write-Warning "Could not delete $GroupName ($sgId) - delete manually if it persists"
}

function Remove-IamRole {
    param([string]$RoleName)
    $ErrorActionPreference = "Continue"

    aws iam get-role --role-name $RoleName --region $AWS_REGION 2>$null | Out-Null
    if ($LASTEXITCODE -ne 0) {
        Write-Info "IAM role $RoleName not found"
        return
    }

    # Detach managed policies
    $attached = aws iam list-attached-role-policies --role-name $RoleName --query 'AttachedPolicies[].PolicyArn' --output text --region $AWS_REGION 2>$null
    foreach ($p in ($attached -split "\s+")) {
        if ($p) { aws iam detach-role-policy --role-name $RoleName --policy-arn $p --region $AWS_REGION 2>$null | Out-Null }
    }

    # Delete inline policies
    $inline = aws iam list-role-policies --role-name $RoleName --query 'PolicyNames' --output text --region $AWS_REGION 2>$null
    foreach ($pn in ($inline -split "\s+")) {
        if ($pn) { aws iam delete-role-policy --role-name $RoleName --policy-name $pn --region $AWS_REGION 2>$null | Out-Null }
    }

    aws iam delete-role --role-name $RoleName --region $AWS_REGION 2>$null | Out-Null
    if ($LASTEXITCODE -eq 0) {
        Write-Info "Deleted IAM role $RoleName"
    }
    else {
        Write-Warning "Could not delete IAM role $RoleName"
    }
}

# ----------------------------------------------------------------
# Teardown: Delete ALL Resources
# ----------------------------------------------------------------

function Remove-AllResources {
    $ErrorActionPreference = "Continue"

    Write-Host ""
    Write-Host "==========================================" -ForegroundColor Red
    Write-Host "  DELETE All Resources for: $Environment" -ForegroundColor Red
    Write-Host "==========================================" -ForegroundColor Red
    Write-Host ""
    Write-Warning "This will PERMANENTLY delete all '$Environment-cognee-*' resources:"
    Write-Host "  ECS Service / Cluster / Task Definitions"
    Write-Host "  ALB / Listeners / Target Group"
    Write-Host "  EFS file system(s) named '$EFS_NAME' (incl. duplicates)"
    Write-Host "  Security Groups (ECS, ALB, EFS)"
    Write-Host "  IAM Roles (exec + task)"
    Write-Host "  CloudWatch log group /ecs/$TASK_FAMILY"
    Write-Host ""
    $confirm = Read-Host "Type 'delete' to confirm"
    if ($confirm -ne "delete") {
        Write-Info "Aborted. No resources were deleted."
        return
    }

    # 1. ECS Service (scale to 0, then force delete)
    Write-Log "Deleting ECS service..."
    $svcStatus = aws ecs describe-services --cluster $CLUSTER_NAME --services $SERVICE_NAME --query 'services[0].status' --output text --region $AWS_REGION 2>$null
    if ($svcStatus -eq "ACTIVE") {
        aws ecs update-service --cluster $CLUSTER_NAME --service $SERVICE_NAME --desired-count 0 --region $AWS_REGION 2>$null | Out-Null
        Write-Info "Scaled service to 0, waiting for tasks to drain..."
        Start-Sleep -Seconds 20
        aws ecs delete-service --cluster $CLUSTER_NAME --service $SERVICE_NAME --force --region $AWS_REGION 2>$null | Out-Null
        Write-Info "ECS service deleted"
    }
    else {
        Write-Info "ECS service not found"
    }

    # 2. Task Definitions (deregister all revisions)
    Write-Log "Deregistering task definitions..."
    $taskDefs = aws ecs list-task-definitions --family-prefix $TASK_FAMILY --query 'taskDefinitionArns' --output text --region $AWS_REGION 2>$null
    if ($taskDefs -and $taskDefs -ne "None") {
        foreach ($td in ($taskDefs -split "\s+")) {
            if ($td) { aws ecs deregister-task-definition --task-definition $td --region $AWS_REGION 2>$null | Out-Null }
        }
        Write-Info "Task definitions deregistered"
    }
    else {
        Write-Info "No task definitions found"
    }

    # 3. ECS Cluster
    Write-Log "Deleting ECS cluster..."
    aws ecs delete-cluster --cluster $CLUSTER_NAME --region $AWS_REGION 2>$null | Out-Null
    if ($LASTEXITCODE -eq 0) { Write-Info "ECS cluster deleted" } else { Write-Info "ECS cluster not found" }

    # 4. ALB Listeners + Load Balancer
    Write-Log "Deleting Application Load Balancer..."
    $albArn = aws elbv2 describe-load-balancers --names $ALB_NAME --query 'LoadBalancers[0].LoadBalancerArn' --output text --region $AWS_REGION 2>$null
    if ($albArn -and $albArn -ne "None") {
        $listeners = aws elbv2 describe-listeners --load-balancer-arn $albArn --query 'Listeners[].ListenerArn' --output text --region $AWS_REGION 2>$null
        foreach ($l in ($listeners -split "\s+")) {
            if ($l) { aws elbv2 delete-listener --listener-arn $l --region $AWS_REGION 2>$null | Out-Null }
        }
        aws elbv2 delete-load-balancer --load-balancer-arn $albArn --region $AWS_REGION 2>$null | Out-Null
        Write-Info "ALB deleted, waiting for ENIs to detach..."
        Start-Sleep -Seconds 30
    }
    else {
        Write-Info "ALB not found"
    }

    # 5. Target Group
    Write-Log "Deleting target group..."
    $tgArn = aws elbv2 describe-target-groups --names $TARGET_GROUP_NAME --query 'TargetGroups[0].TargetGroupArn' --output text --region $AWS_REGION 2>$null
    if ($tgArn -and $tgArn -ne "None") {
        aws elbv2 delete-target-group --target-group-arn $tgArn --region $AWS_REGION 2>$null | Out-Null
        Write-Info "Target group deleted"
    }
    else {
        Write-Info "Target group not found"
    }

    # 6. EFS file system(s) - find ALL by name (cleans up duplicates), delete mount targets first
    Write-Log "Deleting EFS file system(s) named '$EFS_NAME'..."
    $allEfs = aws efs describe-file-systems --query "FileSystems[?Name=='$EFS_NAME'].FileSystemId" --output text --region $AWS_REGION 2>$null
    if ($allEfs -and $allEfs -ne "None") {
        foreach ($fsId in ($allEfs -split "\s+")) {
            if (-not $fsId) { continue }
            $mts = aws efs describe-mount-targets --file-system-id $fsId --query 'MountTargets[].MountTargetId' --output text --region $AWS_REGION 2>$null
            foreach ($mt in ($mts -split "\s+")) {
                if ($mt) { aws efs delete-mount-target --mount-target-id $mt --region $AWS_REGION 2>$null | Out-Null }
            }
            Write-Info "Deleted mount targets for $fsId, waiting..."
            Start-Sleep -Seconds 20
            aws efs delete-file-system --file-system-id $fsId --region $AWS_REGION 2>$null | Out-Null
            if ($LASTEXITCODE -eq 0) { Write-Info "Deleted EFS $fsId" } else { Write-Warning "Could not delete EFS $fsId (mount targets may still be detaching)" }
        }
    }
    else {
        Write-Info "No EFS file systems found"
    }

    # 7. Security Groups (order matters: EFS -> ECS -> ALB to satisfy cross-references)
    Write-Log "Deleting security groups..."
    Start-Sleep -Seconds 15
    Remove-SecurityGroupByName -GroupName $EFS_SECURITY_GROUP_NAME
    Remove-SecurityGroupByName -GroupName $SECURITY_GROUP_NAME
    Remove-SecurityGroupByName -GroupName $ALB_SECURITY_GROUP_NAME

    # 8. IAM Roles
    Write-Log "Deleting IAM roles..."
    Remove-IamRole -RoleName $TASK_EXECUTION_ROLE_NAME
    Remove-IamRole -RoleName $TASK_ROLE_NAME

    # 9. CloudWatch Logs group
    Write-Log "Deleting CloudWatch log group..."
    aws logs delete-log-group --log-group-name "/ecs/$TASK_FAMILY" --region $AWS_REGION 2>$null | Out-Null
    if ($LASTEXITCODE -eq 0) { Write-Info "Deleted log group /ecs/$TASK_FAMILY" } else { Write-Info "Log group not found" }

    Write-Host ""
    Write-Host "==========================================" -ForegroundColor Green
    Write-Log "Teardown Complete!"
    Write-Host "==========================================" -ForegroundColor Green
    Write-Host ""
}

function Main {
    if ($Action -eq "delete") {
        Remove-AllResources
        return
    }

    Write-Host ""
    Write-Host "==========================================" -ForegroundColor Cyan
    Write-Host "  ECS Deployment for Environment: $Environment" -ForegroundColor Cyan
    Write-Host "==========================================" -ForegroundColor Cyan
    Write-Host ""
    
    Test-Prerequisites
    New-EFSFileSystem
    New-SecurityGroups
    New-IAMRoles
    New-ApplicationLoadBalancer
    New-TargetGroup
    New-Listener
    New-ECSCluster
    Register-TaskDefinition
    New-ECSService
    
    Write-Host ""
    Write-Host "==========================================" -ForegroundColor Green
    Write-Log "Deployment Complete!"
    Write-Host "==========================================" -ForegroundColor Green
    Write-Host ""
    Write-Host "Application URL: http://$ALB_DNS" -ForegroundColor Yellow
    Write-Host ""
    Write-Host "Resources Created:" -ForegroundColor Cyan
    Write-Host "  ECS Cluster:       $CLUSTER_NAME"
    Write-Host "  ECS Service:       $SERVICE_NAME"
    Write-Host "  Task Definition:   $TASK_FAMILY"
    Write-Host "  Load Balancer:     $ALB_NAME"
    Write-Host "  Target Group:      $TARGET_GROUP_NAME"
    Write-Host "  EFS File System:   $EFS_FILE_SYSTEM_ID"
    Write-Host "  Task Exec Role:    $TASK_EXECUTION_ROLE_NAME"
    Write-Host "  Task Role:         $TASK_ROLE_NAME"
    Write-Host ""
    Write-Host "Config: environment variables embedded in task definition" -ForegroundColor Cyan
    Write-Host ""
    Write-Host "Applied Tags:" -ForegroundColor Cyan
    Write-Host "  airid:         $TAG_AIRID"
    Write-Host "  Environment:   $TAG_ENVIRONMENT"
    Write-Host "  Owner:         $TAG_OWNER"
    Write-Host "  Project:       $TAG_PROJECT"
    Write-Host ""
}

# Run main function
Main
