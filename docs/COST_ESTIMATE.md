# DeskGraph Step 4 - Cost Estimate

**Last Updated:** 2026-12-15  
**Region:** us-east-1  
**Budget Limit:** $20/month (conservative)

## Cost Breakdown (Monthly)

### 1. Amazon Bedrock (Claude Haiku 4.5)
**Pricing:** $1.00 per 1M input tokens | $5.00 per 1M output tokens

**Usage Assumption (testing scenario, ~20 test conversations):**
- Assume 100 chat messages per test session
- System prompt + user query: ~1,500 input tokens per turn
- Response: ~200 output tokens per turn

**Calculation:**
- 20 sessions × 100 turns = 2,000 invocations
- Input: 2,000 × 1,500 tokens = 3,000,000 tokens = **$3.00**
- Output: 2,000 × 200 tokens = 400,000 tokens = **$2.00**
- **Total Bedrock: ~$5.00/month (testing)**

*Production estimate (10,000 monthly conversations):*
- Input: 10,000 × 1,500 = 15M tokens = **$15.00**
- Output: 10,000 × 200 = 2M tokens = **$10.00**
- **Total Bedrock: ~$25.00/month (production)**

### 2. AWS Lambda (Chat Handler)
**Pricing:** $0.20 per 1M requests | $0.0000166667 per GB-second

**Configuration:** 256 MB, 29s timeout

**Testing Scenario:**
- 2,000 invocations/month
- Avg duration: 2 seconds (most time is waiting for Bedrock)
- Memory: 256 MB

**Calculation:**
- Request cost: 2,000 / 1,000,000 × $0.20 = **$0.0004**
- Compute: 2,000 × 2s × 0.25GB × $0.0000166667 = **$0.00017**
- **Total Lambda: <$0.01/month**

### 3. AWS DynamoDB (Orders Table)
**Pricing:** On-Demand: $1.25 per 1M write units | $0.25 per 1M read units

**Testing Scenario (assuming ~10 orders per conversation):**
- 2,000 invocations × 1-2 queries per session = ~2,000-4,000 reads
- Write traffic: minimal (only new tickets, ~50/month)

**Calculation:**
- Read units: 3,000 reads = **$0.00075**
- Write units: 50 writes = **$0.000063**
- **Total DynamoDB: <$0.01/month**

### 4. API Gateway (HTTP API)
**Pricing:** $0.34 per 1M API calls

**Testing Scenario:**
- 2,000 API calls/month

**Calculation:**
- 2,000 / 1,000,000 × $0.34 = **$0.00068**
- **Total API Gateway: <$0.01/month**

### 5. Amazon Cognito
**Pricing:** Free for first 50,000 MAU (Monthly Active Users)

**Assumption:** ≤50 test users

**Total Cognito: $0.00**

### 6. CloudFront + S3 (Web UI - Optional)
**Pricing:** 
- S3: $0.023 per GB transfer out (after 100GB free)
- CloudFront: $0.085 per GB (global) or less (after 50GB free)

**Assumption (optional web UI, minimal traffic):**
- S3 storage: ~1 MB = **$0.000024**
- Data transfer (100GB free): ~5 GB in test = **$0.00**
- CloudFront (50GB free): ~5 GB = **$0.00**
- **Total S3+CloudFront: <$0.01/month (or $0 if within free tier)**

### 7. CloudWatch Logs
**Pricing:** $0.50 per GB ingested | $0.03 per GB stored

**Configuration:** 1-week retention

**Assumption (~1 KB per invocation):**
- 2,000 invocations × 1 KB ≈ 2 MB/month
- **Total Logs: <$0.01/month**

### 8. AWS Budget Alerts
**Pricing:** Free (included)

**Total Budget Alarms: $0.00**

---

## Summary

| Component | Testing | Production |
|-----------|---------|-----------|
| Bedrock (Haiku 4.5) | $5.00 | $25.00 |
| Lambda | $0.00 | $0.00 |
| DynamoDB | $0.00 | $0.01 |
| API Gateway | $0.00 | $0.00 |
| Cognito | $0.00 | $0.00 |
| S3+CloudFront | $0.00 | $0.01 |
| CloudWatch Logs | $0.00 | $0.00 |
| **TOTAL** | **~$5.00** | **~$25.01** |

---

## Notes

1. **Bedrock dominates cost**: 100% of cost comes from token usage (input + output).
2. **Testing within budget**: Testing estimate ($5/month) is 25% of the $20 budget.
3. **Production within budget**: Production estimate ($25/month) is slightly above budget; can be reduced by:
   - Using Bedrock Batch API (50% discount, unverified)
   - Reducing response verbosity → fewer output tokens
   - Caching system prompt (10% savings with prompt caching)
4. **No NAT gateway cost**: Architecture uses API Gateway (nat-free).
5. **No provisioned capacity**: All services are pay-per-use.
6. **Free tier benefits**: 
   - Cognito: 50,000 MAU free
   - CloudFront: 50 GB transfer free/month
   - S3: 100 GB transfer free/month
7. **Budget alarm**: Configured at $20/month, will alert at 80% and 100% spending.

---

## Assumptions & Risks

| Assumption | Impact | Mitigation |
|-----------|--------|-----------|
| Token count estimates | ±50% variance | Monitor actual usage after first deploy |
| System prompt cache hit rate | Could reduce 5-10% | Implement prompt caching (future) |
| Response length (~200 tokens) | High variance (50-500) | Use sampling + test varied queries |
| Bedrock throttling | None expected at <10k/mo | Monitor throttle errors in CloudWatch |
| Memory size (256 MB) | May be oversized | Can reduce to 128 MB to save $0.000x |

---

## Verification Checklist

- [x] Bedrock Haiku 4.5 pricing verified from official sources ($1/$5 per 1M tokens)
- [x] Lambda pricing ($0.20/1M requests + $0.0000166667/GB-s)
- [x] DynamoDB on-demand pricing verified
- [x] API Gateway HTTP API pricing verified
- [x] Cognito free tier confirmed (50k MAU)
- [x] No NAT gateway in architecture (saves ~$32/month)
- [x] No provisioned capacity (scales to zero when idle)
- [ ] AgentCore Memory pricing (needs verification - assumed free or minimal)
- [ ] AgentCore Runtime/Gateway additional charges (needs verification)

---

## Next Steps

1. **Get approval** for this cost estimate
2. **Deploy to AWS** (auth stack first, then agentcore runtime, then app stack)
3. **Monitor actual costs** in CloudWatch for first week
4. **Adjust budget** if actual usage diverges significantly
5. **Optimize** if spending approaches limit (Batch API, caching, etc.)
