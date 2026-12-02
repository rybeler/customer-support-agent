# Functional Test Results

All seven invocations below ran against the same deployed agent:

- Agent: `CustomerSupport-v9z089HG8t` (container deployment, linux/arm64)
- Account: 973839712421, region us-east-1
- Date: 2026-12-02

Prompts are verbatim from README.md Part 3. Each block keeps the runtime banner so the
ARN, request id and session id are visible alongside the response.

Terminal screenshots of the same seven invocations are in `screenshots/`.

## Test 1 — Order Tracking (Gateway, apiGateway target)

```
$ agentcore invoke '{"prompt": "Can you track order ORD-001?", "customer_id": "CUST-123", "session_id": "t1"}'

╭────────────────────────────── CustomerSupport ───────────────────────────────╮
│ Session: c25452f5-5e24-4467-ab28-eeeb08edb294                                │
│ Request ID: e2788442-85f5-4fd7-b384-729627f96c13                             │
│ ARN:                                                                         │
│ arn:aws:bedrock-agentcore:us-east-1:973839712421:runtime/CustomerSupport-v9z │
│ 089HG8t                                                                      │
│ Logs: aws logs tail                                                          │
│ /aws/bedrock-agentcore/runtimes/CustomerSupport-v9z089HG8t-DEFAULT           │
│ --log-stream-name-prefix "2026/12/02/[runtime-logs]" --follow                │
│       aws logs tail                                                          │
│ /aws/bedrock-agentcore/runtimes/CustomerSupport-v9z089HG8t-DEFAULT           │
│ --log-stream-name-prefix "2026/12/02/[runtime-logs]" --since 1h              │
│ GenAI Dashboard:                                                             │
│ https://console.aws.amazon.com/cloudwatch/home?region=us-east-1#gen-ai-obser │
│ vability/agent-core                                                          │
╰──────────────────────────────────────────────────────────────────────────────╯

Response:
Your order ORD-001 has been shipped via UPS with tracking number TRK987654321. 
The estimated delivery date is December 4, 2026.
```

## Test 2 — Refund Processing (Gateway, lambda target)

```
$ agentcore invoke '{"prompt": "I want to return my Kindle Paperwhite (ORD-002). Please initiate a refund.", "customer_id": "CUST-123", "session_id": "t2"}'

╭────────────────────────────── CustomerSupport ───────────────────────────────╮
│ Session: c25452f5-5e24-4467-ab28-eeeb08edb294                                │
│ Request ID: e3b05972-ea27-4c85-8bd6-7414fe08b75d                             │
│ ARN:                                                                         │
│ arn:aws:bedrock-agentcore:us-east-1:973839712421:runtime/CustomerSupport-v9z │
│ 089HG8t                                                                      │
│ Logs: aws logs tail                                                          │
│ /aws/bedrock-agentcore/runtimes/CustomerSupport-v9z089HG8t-DEFAULT           │
│ --log-stream-name-prefix "2026/12/02/[runtime-logs]" --follow                │
│       aws logs tail                                                          │
│ /aws/bedrock-agentcore/runtimes/CustomerSupport-v9z089HG8t-DEFAULT           │
│ --log-stream-name-prefix "2026/12/02/[runtime-logs]" --since 1h              │
│ GenAI Dashboard:                                                             │
│ https://console.aws.amazon.com/cloudwatch/home?region=us-east-1#gen-ai-obser │
│ vability/agent-core                                                          │
╰──────────────────────────────────────────────────────────────────────────────╯

Response:
Your refund for the Kindle Paperwhite (Order #ORD-002) has been approved. The 
amount of $139.99 will appear in your account within 3-5 business days. Your 
refund ID is **REF-TXRDFT9L**.
```

## Test 3 — Knowledge Base (RAG)

```
$ agentcore invoke '{"prompt": "What are the benefits of the Platinum loyalty tier?", "customer_id": "CUST-123", "session_id": "t3"}'

╭────────────────────────────── CustomerSupport ───────────────────────────────╮
│ Session: c25452f5-5e24-4467-ab28-eeeb08edb294                                │
│ Request ID: 8975f791-1f73-46c6-8ce0-ff835bfb1dc1                             │
│ ARN:                                                                         │
│ arn:aws:bedrock-agentcore:us-east-1:973839712421:runtime/CustomerSupport-v9z │
│ 089HG8t                                                                      │
│ Logs: aws logs tail                                                          │
│ /aws/bedrock-agentcore/runtimes/CustomerSupport-v9z089HG8t-DEFAULT           │
│ --log-stream-name-prefix "2026/12/02/[runtime-logs]" --follow                │
│       aws logs tail                                                          │
│ /aws/bedrock-agentcore/runtimes/CustomerSupport-v9z089HG8t-DEFAULT           │
│ --log-stream-name-prefix "2026/12/02/[runtime-logs]" --since 1h              │
│ GenAI Dashboard:                                                             │
│ https://console.aws.amazon.com/cloudwatch/home?region=us-east-1#gen-ai-obser │
│ vability/agent-core                                                          │
╰──────────────────────────────────────────────────────────────────────────────╯

Response:
Based on the loyalty program information, the **Platinum tier benefits** are:

- **Free same-day shipping**
- **15% discount** on purchases
- **Priority customer support**

Since you're currently a Gold member with 4,250 points, you'll need to earn just
750 more points to reach the Platinum tier and unlock these benefits. As your 
favorite category is audio equipment, remember that Amazon devices (like audio 
equipment) earn **2 points per $1 spent**, which will help you reach Platinum 
status faster.
```

## Test 4a — Memory, Session A (establishes the facts)

```
$ agentcore invoke '{"prompt": "Hi, I am Jane. I prefer concise responses.", "customer_id": "CUST-123", "session_id": "s-A"}'

╭────────────────────────────── CustomerSupport ───────────────────────────────╮
│ Session: c25452f5-5e24-4467-ab28-eeeb08edb294                                │
│ Request ID: b4091681-b779-4fe1-bc4e-8611b7021bcc                             │
│ ARN:                                                                         │
│ arn:aws:bedrock-agentcore:us-east-1:973839712421:runtime/CustomerSupport-v9z │
│ 089HG8t                                                                      │
│ Logs: aws logs tail                                                          │
│ /aws/bedrock-agentcore/runtimes/CustomerSupport-v9z089HG8t-DEFAULT           │
│ --log-stream-name-prefix "2026/12/02/[runtime-logs]" --follow                │
│       aws logs tail                                                          │
│ /aws/bedrock-agentcore/runtimes/CustomerSupport-v9z089HG8t-DEFAULT           │
│ --log-stream-name-prefix "2026/12/02/[runtime-logs]" --since 1h              │
│ GenAI Dashboard:                                                             │
│ https://console.aws.amazon.com/cloudwatch/home?region=us-east-1#gen-ai-obser │
│ vability/agent-core                                                          │
╰──────────────────────────────────────────────────────────────────────────────╯

Response:
Hello Jane! I’ve noted your preference for concise responses. How can I assist 
you today?
```

## Test 4b — Memory, Session B (cross-session recall)

```
$ agentcore invoke '{"prompt": "Do you remember my name and communication preference?", "customer_id": "CUST-123", "session_id": "s-B"}'

╭────────────────────────────── CustomerSupport ───────────────────────────────╮
│ Session: c25452f5-5e24-4467-ab28-eeeb08edb294                                │
│ Request ID: 47ea0b6d-dbb0-4527-b9ef-710e216b3863                             │
│ ARN:                                                                         │
│ arn:aws:bedrock-agentcore:us-east-1:973839712421:runtime/CustomerSupport-v9z │
│ 089HG8t                                                                      │
│ Logs: aws logs tail                                                          │
│ /aws/bedrock-agentcore/runtimes/CustomerSupport-v9z089HG8t-DEFAULT           │
│ --log-stream-name-prefix "2026/12/02/[runtime-logs]" --follow                │
│       aws logs tail                                                          │
│ /aws/bedrock-agentcore/runtimes/CustomerSupport-v9z089HG8t-DEFAULT           │
│ --log-stream-name-prefix "2026/12/02/[runtime-logs]" --since 1h              │
│ GenAI Dashboard:                                                             │
│ https://console.aws.amazon.com/cloudwatch/home?region=us-east-1#gen-ai-obser │
│ vability/agent-core                                                          │
╰──────────────────────────────────────────────────────────────────────────────╯

Response:
I don't retain personal identifiers like your name, but I do remember your 
communication preference for concise responses and that your favorite product 
category is audio equipment.
```

## Test 5 — Loyalty Discount (Code Interpreter sandbox)

```
$ agentcore invoke '{"prompt": "I am a Gold member with 4250 points. Calculate my discount on a $150 standard order.", "customer_id": "CUST-123", "session_id": "t5"}'

╭────────────────────────────── CustomerSupport ───────────────────────────────╮
│ Session: c25452f5-5e24-4467-ab28-eeeb08edb294                                │
│ Request ID: 517afd03-a38a-4bda-8acc-e47cf8646621                             │
│ ARN:                                                                         │
│ arn:aws:bedrock-agentcore:us-east-1:973839712421:runtime/CustomerSupport-v9z │
│ 089HG8t                                                                      │
│ Logs: aws logs tail                                                          │
│ /aws/bedrock-agentcore/runtimes/CustomerSupport-v9z089HG8t-DEFAULT           │
│ --log-stream-name-prefix "2026/12/02/[runtime-logs]" --follow                │
│       aws logs tail                                                          │
│ /aws/bedrock-agentcore/runtimes/CustomerSupport-v9z089HG8t-DEFAULT           │
│ --log-stream-name-prefix "2026/12/02/[runtime-logs]" --since 1h              │
│ GenAI Dashboard:                                                             │
│ https://console.aws.amazon.com/cloudwatch/home?region=us-east-1#gen-ai-obser │
│ vability/agent-core                                                          │
╰──────────────────────────────────────────────────────────────────────────────╯

Response:
### Your Discount Calculation (Gold Member)

**Order total:** $150.00  
**Your discount:** **$51.00**  
**Final total:** **$99.00**

**Breakdown:**
- **Points redeemed:** 4,000 points ($40.00 value)  
- **Gold tier discount:** 10% ($11.00)  

**Remaining points:** 349 points  
**Points earned on this order:** 99 points
```

## Test 6 — Browser Tool (live web page)

```
$ agentcore invoke '{"prompt": "Go to https://www.udacity.com and tell me the page title.", "customer_id": "CUST-123", "session_id": "t6"}'

╭────────────────────────────── CustomerSupport ───────────────────────────────╮
│ Session: c25452f5-5e24-4467-ab28-eeeb08edb294                                │
│ Request ID: 3ead859b-c919-4783-91f0-486b77ba46e3                             │
│ ARN:                                                                         │
│ arn:aws:bedrock-agentcore:us-east-1:973839712421:runtime/CustomerSupport-v9z │
│ 089HG8t                                                                      │
│ Logs: aws logs tail                                                          │
│ /aws/bedrock-agentcore/runtimes/CustomerSupport-v9z089HG8t-DEFAULT           │
│ --log-stream-name-prefix "2026/12/02/[runtime-logs]" --follow                │
│       aws logs tail                                                          │
│ /aws/bedrock-agentcore/runtimes/CustomerSupport-v9z089HG8t-DEFAULT           │
│ --log-stream-name-prefix "2026/12/02/[runtime-logs]" --since 1h              │
│ GenAI Dashboard:                                                             │
│ https://console.aws.amazon.com/cloudwatch/home?region=us-east-1#gen-ai-obser │
│ vability/agent-core                                                          │
╰──────────────────────────────────────────────────────────────────────────────╯

Response:
The page title of https://www.udacity.com is:

**"Learn the Latest Tech Skills; Advance Your Career | Udacity"**
```

