#!/bin/bash
#
# migrate-to-ecs.sh
# Migrates Kubernetes agent deployments from jegapoc namespace to AWS ECS (Fargate).
#
# Prerequisites:
#   - AWS CLI v2 installed and configured
#   - Appropriate IAM permissions for ECS, IAM, EC2, CloudWatch Logs, Secrets Manager
#
# Usage:
#   chmod +x migrate-to-ecs.sh
#   ./migrate-to-ecs.sh
#
set -euo pipefail

# Prevent Git Bash (MSYS) from converting /paths to C:/Users/... on Windows
export MSYS_NO_PATHCONV=1
export MSYS2_ARG_CONV_EXCL="*"

# ============================================================
# CONFIGURATION — Update these values for your environment
# ============================================================
AWS_REGION="us-east-1"
CLUSTER_NAME="jegapoc-cluster"
ECR_IMAGE="787673060237.dkr.ecr.us-east-1.amazonaws.com/riai-integrationhub/agent:jegaagent"
LOG_GROUP="/ecs/jegapoc"
CONTAINER_PORT=8000

# Networking — replace with your actual VPC resources
VPC_ID="vpc-0c6323964db924598"            # e.g. vpc-0abc1234def567890
SUBNETS="subnet-00a8fc6c4a1ea4836, subnet-03e1f25664ba77be9"           # comma-separated, e.g. "subnet-aaa,subnet-bbb"
SECURITY_GROUP="sg-018bfaf078a4349d0"    # e.g. sg-0abc1234def567890

# Secrets Manager ARN that holds the equivalent of K8s secret "agent-env"
# Store all key-value pairs from the K8s secret in this Secrets Manager secret.
SECRETS_MANAGER_ARN=""  # e.g. arn:aws:secretsmanager:us-east-1:787673060237:secret:jegapoc/agent-env-XXXXXX

# IAM Role names (will be created if they don't exist)
EXECUTION_ROLE_NAME="ecsTaskExecutionRole-jegapoc"
TASK_ROLE_NAME="ecsTaskRole-jegapoc"

# Agent definitions: name | agent-type env value | CPU (units) | Memory (MiB)
# K8s: requests 1 CPU / 2Gi, limits 2 CPU / 4Gi → ECS Fargate: 2048 CPU (2 vCPU), 4096 MiB
AGENTS=(
  "agent-ui-developer|ui_developer|2048|4096"
  "agent-developer|developer|2048|4096"
  "agent-tester|tester|2048|4096"
  "agent-business-analyst|business_analyst|2048|4096"
  "agent-architect|architect|2048|4096"
  "agent-scrum-master|scrum_master|2048|4096"
  "agent-ux-expert|ux_expert|2048|4096"
)

# ============================================================
# HELPER FUNCTIONS
# ============================================================
log() {
  echo ""
  echo "=============================="
  echo "[$(date '+%Y-%m-%d %H:%M:%S')] $1"
  echo "=============================="
}

check_prerequisites() {
  log "Checking prerequisites"

  if ! command -v aws &> /dev/null; then
    echo "ERROR: AWS CLI is not installed. Please install it first."
    exit 1
  fi

  if [ -z "$VPC_ID" ] || [ -z "$SUBNETS" ] || [ -z "$SECURITY_GROUP" ]; then
    echo "ERROR: VPC_ID, SUBNETS, and SECURITY_GROUP must be set."
    echo "       Edit this script and fill in the networking section."
    exit 1
  fi

  if [ -z "$SECRETS_MANAGER_ARN" ]; then
    echo "WARNING: SECRETS_MANAGER_ARN is not set."
    echo "         Agents will NOT receive environment secrets from 'agent-env'."
    echo "         Set it later and update the task definitions."
  fi

  echo "All prerequisites OK."
}

# ============================================================
# STEP 1: Create CloudWatch Log Group
# ============================================================
create_log_group() {
  log "Creating CloudWatch Log Group: $LOG_GROUP"

  if aws logs describe-log-groups --log-group-name-prefix "$LOG_GROUP" --region "$AWS_REGION" \
     --query "logGroups[?logGroupName=='$LOG_GROUP']" --output text | grep -q "$LOG_GROUP"; then
    echo "Log group $LOG_GROUP already exists. Skipping."
  else
    aws logs create-log-group \
      --log-group-name "$LOG_GROUP" \
      --region "$AWS_REGION"
    echo "Log group $LOG_GROUP created."
  fi
}

# ============================================================
# STEP 2: Create IAM Roles
# ============================================================
create_iam_roles() {
  log "Creating IAM Roles"

  # --- ECS Task Execution Role ---
  if aws iam get-role --role-name "$EXECUTION_ROLE_NAME" &> /dev/null; then
    echo "Execution role $EXECUTION_ROLE_NAME already exists."
  else
    echo "Creating ECS Task Execution Role: $EXECUTION_ROLE_NAME"
    aws iam create-role \
      --role-name "$EXECUTION_ROLE_NAME" \
      --assume-role-policy-document '{
        "Version": "2012-10-17",
        "Statement": [{
          "Effect": "Allow",
          "Principal": { "Service": "ecs-tasks.amazonaws.com" },
          "Action": "sts:AssumeRole"
        }]
      }'

    aws iam attach-role-policy \
      --role-name "$EXECUTION_ROLE_NAME" \
      --policy-arn "arn:aws:iam::aws:policy/service-role/AmazonECSTaskExecutionRolePolicy"

    # Allow pulling secrets from Secrets Manager
    aws iam put-role-policy \
      --role-name "$EXECUTION_ROLE_NAME" \
      --policy-name "SecretsManagerAccess" \
      --policy-document '{
        "Version": "2012-10-17",
        "Statement": [{
          "Effect": "Allow",
          "Action": [
            "secretsmanager:GetSecretValue"
          ],
          "Resource": "*"
        }]
      }'
    echo "Execution role created and policies attached."
  fi

  EXECUTION_ROLE_ARN=$(aws iam get-role --role-name "$EXECUTION_ROLE_NAME" \
    --query 'Role.Arn' --output text)
  echo "Execution Role ARN: $EXECUTION_ROLE_ARN"

  # --- ECS Task Role (for application-level permissions) ---
  if aws iam get-role --role-name "$TASK_ROLE_NAME" &> /dev/null; then
    echo "Task role $TASK_ROLE_NAME already exists."
  else
    echo "Creating ECS Task Role: $TASK_ROLE_NAME"
    aws iam create-role \
      --role-name "$TASK_ROLE_NAME" \
      --assume-role-policy-document '{
        "Version": "2012-10-17",
        "Statement": [{
          "Effect": "Allow",
          "Principal": { "Service": "ecs-tasks.amazonaws.com" },
          "Action": "sts:AssumeRole"
        }]
      }'
    echo "Task role created."
  fi

  TASK_ROLE_ARN=$(aws iam get-role --role-name "$TASK_ROLE_NAME" \
    --query 'Role.Arn' --output text)
  echo "Task Role ARN: $TASK_ROLE_ARN"
}

# ============================================================
# STEP 3: Create ECS Cluster
# ============================================================
create_ecs_cluster() {
  log "Creating ECS Cluster: $CLUSTER_NAME"

  EXISTING=$(aws ecs describe-clusters --clusters "$CLUSTER_NAME" --region "$AWS_REGION" \
    --query "clusters[?clusterName=='$CLUSTER_NAME' && status=='ACTIVE'].clusterName" --output text 2>/dev/null || true)

  if [ "$EXISTING" == "$CLUSTER_NAME" ]; then
    echo "Cluster $CLUSTER_NAME already exists and is ACTIVE."
  else
    aws ecs create-cluster \
      --cluster-name "$CLUSTER_NAME" \
      --capacity-providers FARGATE \
      --default-capacity-provider-strategy capacityProvider=FARGATE,weight=1 \
      --region "$AWS_REGION"
    echo "Cluster $CLUSTER_NAME created."
  fi
}

# ============================================================
# STEP 4: Register Task Definitions
# ============================================================
register_task_definition() {
  local SERVICE_NAME="$1"
  local AGENT_TYPE="$2"
  local CPU="$3"
  local MEMORY="$4"

  echo "  Registering task definition: $SERVICE_NAME (AGENT_TYPE=$AGENT_TYPE)"

  # Build the secrets block if SECRETS_MANAGER_ARN is set
  SECRETS_BLOCK=""
  if [ -n "$SECRETS_MANAGER_ARN" ]; then
    SECRETS_BLOCK=$(cat <<SECRETS_EOF
      "secrets": [
        {
          "name": "AGENT_ENV_SECRETS",
          "valueFrom": "$SECRETS_MANAGER_ARN"
        }
      ],
SECRETS_EOF
    )
  fi

  # Create the task definition JSON
  TASK_DEF=$(cat <<EOF
{
  "family": "${SERVICE_NAME}",
  "networkMode": "awsvpc",
  "requiresCompatibilities": ["FARGATE"],
  "cpu": "${CPU}",
  "memory": "${MEMORY}",
  "executionRoleArn": "${EXECUTION_ROLE_ARN}",
  "taskRoleArn": "${TASK_ROLE_ARN}",
  "containerDefinitions": [
    {
      "name": "agent",
      "image": "${ECR_IMAGE}",
      "essential": true,
      "portMappings": [
        {
          "containerPort": ${CONTAINER_PORT},
          "protocol": "tcp"
        }
      ],
      "environment": [
        {
          "name": "AGENT_TYPE",
          "value": "${AGENT_TYPE}"
        },
        {
          "name": "UVICORN_LOG_LEVEL",
          "value": "debug"
        }
      ],
      "logConfiguration": {
        "logDriver": "awslogs",
        "options": {
          "awslogs-group": "${LOG_GROUP}",
          "awslogs-region": "${AWS_REGION}",
          "awslogs-stream-prefix": "${SERVICE_NAME}"
        }
      },
      "healthCheck": {
        "command": ["CMD-SHELL", "curl -f http://localhost:${CONTAINER_PORT}/health || exit 1"],
        "interval": 30,
        "timeout": 5,
        "retries": 3,
        "startPeriod": 60
      }
    }
  ]
}
EOF
  )

  # If Secrets Manager ARN is provided, inject secrets into container definition
  if [ -n "$SECRETS_MANAGER_ARN" ]; then
    TASK_DEF=$(echo "$TASK_DEF" | python3 -c "
import sys, json
td = json.load(sys.stdin)
td['containerDefinitions'][0]['secrets'] = [
    {'name': 'AGENT_ENV_SECRETS', 'valueFrom': '${SECRETS_MANAGER_ARN}'}
]
print(json.dumps(td))
" 2>/dev/null || echo "$TASK_DEF")
  fi

  echo "$TASK_DEF" > "/tmp/${SERVICE_NAME}-task-def.json"

  aws ecs register-task-definition \
    --cli-input-json "file:///tmp/${SERVICE_NAME}-task-def.json" \
    --region "$AWS_REGION" > /dev/null

  echo "  ✓ Task definition registered: $SERVICE_NAME"
}

# ============================================================
# STEP 5: Create ECS Services
# ============================================================
create_ecs_service() {
  local SERVICE_NAME="$1"

  echo "  Creating ECS service: $SERVICE_NAME"

  EXISTING_SVC=$(aws ecs describe-services \
    --cluster "$CLUSTER_NAME" \
    --services "$SERVICE_NAME" \
    --region "$AWS_REGION" \
    --query "services[?serviceName=='$SERVICE_NAME' && status=='ACTIVE'].serviceName" \
    --output text 2>/dev/null || true)

  if [ "$EXISTING_SVC" == "$SERVICE_NAME" ]; then
    echo "  Service $SERVICE_NAME already exists. Updating..."
    aws ecs update-service \
      --cluster "$CLUSTER_NAME" \
      --service "$SERVICE_NAME" \
      --task-definition "$SERVICE_NAME" \
      --desired-count 1 \
      --force-new-deployment \
      --region "$AWS_REGION" > /dev/null
    echo "  ✓ Service updated: $SERVICE_NAME"
  else
    aws ecs create-service \
      --cluster "$CLUSTER_NAME" \
      --service-name "$SERVICE_NAME" \
      --task-definition "$SERVICE_NAME" \
      --desired-count 1 \
      --launch-type FARGATE \
      --network-configuration "awsvpcConfiguration={subnets=[${SUBNETS}],securityGroups=[${SECURITY_GROUP}],assignPublicIp=ENABLED}" \
      --deployment-configuration "maximumPercent=200,minimumHealthyPercent=100" \
      --enable-execute-command \
      --region "$AWS_REGION" > /dev/null
    echo "  ✓ Service created: $SERVICE_NAME"
  fi
}

# ============================================================
# STEP 6: Create Service Discovery (Cloud Map) — Optional
# ============================================================
create_service_discovery() {
  log "Service Discovery (AWS Cloud Map) — Optional"
  echo "To enable service-to-service communication (like K8s Services),"
  echo "create a Cloud Map namespace and register services:"
  echo ""
  echo "  aws servicediscovery create-private-dns-namespace \\"
  echo "    --name jegapoc.local \\"
  echo "    --vpc $VPC_ID \\"
  echo "    --region $AWS_REGION"
  echo ""
  echo "Then attach service discovery to each ECS service."
  echo "Refer to: https://docs.aws.amazon.com/AmazonECS/latest/developerguide/service-discovery.html"
}

# ============================================================
# MAIN EXECUTION
# ============================================================
main() {
  echo "╔══════════════════════════════════════════════════════════╗"
  echo "║   K8s → ECS Migration Script for jegapoc Agents        ║"
  echo "║   Agents: 7 | Platform: AWS Fargate                    ║"
  echo "╚══════════════════════════════════════════════════════════╝"

  check_prerequisites
  create_log_group
  create_iam_roles
  create_ecs_cluster

  # Register task definitions for all agents
  log "Registering Task Definitions"
  for AGENT_DEF in "${AGENTS[@]}"; do
    IFS='|' read -r NAME TYPE CPU MEM <<< "$AGENT_DEF"
    register_task_definition "$NAME" "$TYPE" "$CPU" "$MEM"
  done

  # Create ECS services for all agents
  log "Creating ECS Services"
  for AGENT_DEF in "${AGENTS[@]}"; do
    IFS='|' read -r NAME TYPE CPU MEM <<< "$AGENT_DEF"
    create_ecs_service "$NAME"
  done

  create_service_discovery

  log "Migration Complete!"
  echo ""
  echo "Summary:"
  echo "  Cluster:  $CLUSTER_NAME"
  echo "  Region:   $AWS_REGION"
  echo "  Services: ${#AGENTS[@]} agents deployed"
  echo ""
  echo "┌──────────────────────────────────────────────────────────┐"
  echo "│  NEXT STEPS                                              │"
  echo "├──────────────────────────────────────────────────────────┤"
  echo "│  1. Verify services are running:                         │"
  echo "│     aws ecs list-services --cluster $CLUSTER_NAME        │"
  echo "│                                                          │"
  echo "│  2. Check task status:                                   │"
  echo "│     aws ecs list-tasks --cluster $CLUSTER_NAME           │"
  echo "│                                                          │"
  echo "│  3. View logs:                                           │"
  echo "│     aws logs tail $LOG_GROUP --follow                    │"
  echo "│                                                          │"
  echo "│  4. (Optional) Set up an ALB for external access         │"
  echo "│  5. (Optional) Configure auto-scaling policies           │"
  echo "│  6. (Optional) Set up Cloud Map for service discovery    │"
  echo "└──────────────────────────────────────────────────────────┘"
}

main "$@"
