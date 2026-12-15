# DeskGraph Deployment Guide

Complete AWS deployment instructions. **Time**: 15-20 minutes. **Cost**: ~$0.05 test, ~$5/month ongoing.

## Table of Contents
1. [Prerequisites](#prerequisites)
2. [Step 1: Deploy Cognito](#step-1-deploy-cognito)
3. [Step 2: Deploy AgentCore Runtime](#step-2-deploy-agentcore-runtime)
4. [Step 3: Deploy Application](#step-3-deploy-application)
5. [Step 4: Verify](#step-4-verify)
6. [Step 5: Teardown](#step-5-teardown)
7. [Troubleshooting](#troubleshooting)

## Prerequisites

### AWS Setup
- AWS Account with Bedrock enabled in us-east-1
- Enable Claude Haiku 4.5: Go to [Bedrock Console](https://console.aws.amazon.com/bedrock) → Model access

### Local Tools
```bash
# Install
aws --version          # AWS CLI 2.36+
node --version         # Node 24+
python --version       # Python 3.12
uv --version           # uv 0.12+

# Configure AWS credentials
aws configure
# Enter: Access Key, Secret Key, region (us-east-1), format (json)

# Verify
aws sts get-caller-identity
```

## Step 1: Deploy Cognito

```bash
cd deskgraph/infra

# Deploy Cognito stack
cdk deploy deskgraph-auth --yes

# Outputs:
# UserPoolId = us-east-1_XXXXXXXXX
# UserPoolClientId = abc123def456...
# DiscoveryUrl = https://cognito-idp.us-east-1.amazonaws.com/...

# SAVE THESE - needed in Step 3
```

**What it creates:**
- Cognito user pool: `deskgraph-users`
- Two groups: `customers`, `staff`
- App client for JWT tokens

**Cost**: Free (up to 50k users)  
**Time**: ~1 min

## Step 2: Deploy AgentCore Runtime

```bash
cd ..

# Deploy runtime
agentcore deploy

# Output: deployed project 'deskgraph' to target 'default'
```

**Get Runtime ARN:**
```bash
# Option 1: via CLI
agentcore runtime list

# Option 2: via AWS CLI
aws cloudformation describe-stacks \
  --stack-name AgentCore-deskgraph-default \
  --region us-east-1 \
  --query 'Stacks[0].Outputs[?contains(OutputKey, `RuntimeArn`)].OutputValue' \
  --output text
```

**What it creates:**
- LangGraph agent runtime
- AgentCore Memory (7-day sessions)
- AgentCore Gateway (MCP for tools)

**Cost**: Included in Bedrock tokens  
**Time**: ~5-10 min

## Step 3: Deploy Application

### 3.1 Create inputs.json

```bash
cd infra

# Replace VALUES from Steps 1-2:
cat > inputs.json << 'EOF'
{
  "region": "us-east-1",
  "user_pool_id": "us-east-1_Y3aAKUmzM",
  "client_id": "6dmla6of950scd1u83077lqvv0",
  "alert_email": "your-email@example.com",
  "runtime_arn": "arn:aws:bedrock-agentcore:us-east-1:ACCOUNT:runtime/deskgraph_default_agent-..."
}
EOF
```

### 3.2 Deploy

```bash
# Deploy app stack
cdk deploy deskgraph-app --yes

# Outputs:
# ApiUrl = https://oaxuuv8482.execute-api.us-east-1.amazonaws.com
# SiteUrl = https://d630fe498a9s1.cloudfront.net
# OrdersTableName = deskgraph-orders

# SAVE APIURL - needed for testing
```

**What it creates:**
- API Gateway HTTP API + JWT authorizer
- Chat Lambda (256MB, 29s timeout)
- DynamoDB table (pay-per-request)
- S3 + CloudFront (optional web UI)
- CloudWatch Logs (1-week retention)
- Budget alarm ($20/month limit)

**Cost**: ~$0.01-0.05 for deployment, ~$5/month ongoing  
**Time**: ~4-5 min

## Step 4: Verify

### Test API (should return Unauthorized - this is correct!)

```bash
API_URL="https://oaxuuv8482.execute-api.us-east-1.amazonaws.com"

curl -X POST ${API_URL}/chat \
  -H "Content-Type: application/json" \
  -d '{"prompt":"test"}'

# Response: {"message":"Unauthorized"}
# ✅ CORRECT - JWT authorizer is working!
```

### Check Stacks

```bash
aws cloudformation list-stacks --region us-east-1 \
  --query "StackSummaries[?contains(StackName, 'deskgraph') && StackStatus == 'CREATE_COMPLETE'].StackName"

# Should show:
# deskgraph-auth
# deskgraph-app
# AgentCore-deskgraph-default
```

### Check DynamoDB

```bash
aws dynamodb describe-table --table-name deskgraph-orders --region us-east-1
```

## Step 5: Teardown (Clean Up)

**Destroy in reverse order:**

```bash
# 1. Destroy app stack
cd infra
cdk destroy deskgraph-app --force

# 2. Remove AgentCore resources
cd ..
agentcore remove all --yes

# 3. Destroy auth stack
cd infra
cdk destroy deskgraph-auth --force

# 4. Verify empty
aws cloudformation list-stacks --region us-east-1 \
  --query "StackSummaries[?contains(StackName, 'deskgraph') && StackStatus != 'DELETE_COMPLETE'].StackName"

# Should return: (empty)
# ✅ All resources deleted, no more charges
```

## Troubleshooting

| Problem | Solution |
|---------|----------|
| "cdk: command not found" | `npm install -g aws-cdk@latest` |
| "AgentCore-deskgraph-default does not exist" | Normal on first deploy, check `agentcore deploy` completed |
| "RUNTIME_ARN not configured" (Lambda error) | Ensure `infra/inputs.json` has correct `runtime_arn` |
| "{\"message\":\"Unauthorized\"}" from API | ✅ This is CORRECT - JWT authorizer working |
| Budget alarm not emailing | Check email in inputs.json, confirm SNS subscription |
| "Stack does not exist" error during destroy | Normal, stacks are deleting. Try again. |
| High AWS charges | Destroy immediately (Step 5). Check CloudWatch logs. |

## Production

For production:
- Use existing Cognito pool
- Enable Cedar policies in agentcore.json
- Deploy web UI (optional)
- Seed real users
- Monitor costs (AWS Billing Console)
- Set up CI/CD (GitHub Actions)
- Enable WAF (set `enable_waf: true`)

---

**Next**: Read [COST_ESTIMATE.md](COST_ESTIMATE.md) for cost optimization.
