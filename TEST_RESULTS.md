# Functional Test Results

Agent: `CustomerSupport-v9z089HG8t` (container deployment, ARM64)
Account: 973839712421 / us-east-1
Date: 2026-12-02

Prompts are verbatim from README.md Part 3.

### Test 4 — Memory (Session A)
```
$ agentcore invoke '{"prompt": "Hi, I am Jane. I prefer concise responses.", "customer_id": "CUST-123", "session_id": "s-A"}'
Response:
Hello Jane! I’ve noted your preference for concise responses. If you need 
anything regarding your order ORD-001 (shipped via UPS, tracking TRK987654321, 
estimated delivery December 4, 2026) or audio equipment, just let me know.
```

### Test 1 — Order Tracking
```
$ agentcore invoke '{"prompt": "Can you track order ORD-001?", "customer_id": "CUST-123", "session_id": "t1"}'
Response:
Your order ORD-001 is **shipped** via UPS with tracking number **TRK987654321** 
and is estimated to arrive on **December 4, 2026**. The order includes one 
Wireless Headphones Pro priced at **$89.99**.
```

### Test 2 — Refund Processing
```
$ agentcore invoke '{"prompt": "I want to return my Kindle Paperwhite (ORD-002). Please initiate a refund.", "customer_id": "CUST-123", "session_id": "t2"}'
Response:
Perfect. Your refund for the Kindle Paperwhite (Order #ORD-002) has been 
**approved**.

- **Refund ID:** REF-IU7TMXM0
- **Amount:** $139.99
- **Timeline:** Credit will appear in your account in **3-5 business days**

The refund has been processed as of December 2, 2026 at 6:00 PM UTC.
```

### Test 3 — Knowledge Base (RAG)
```
$ agentcore invoke '{"prompt": "What are the benefits of the Platinum loyalty tier?", "customer_id": "CUST-123", "session_id": "t3"}'
Response:
The Platinum loyalty tier offers these key benefits:

- **15% discount** on purchases
- **Free same-day shipping** on eligible items
- **Priority customer support** access

These benefits apply whenever you shop, and your tier status remains as long as 
you maintain at least 5000 points in your account.
```

### Test 5 — Loyalty Discount Calculation
```
$ agentcore invoke '{"prompt": "I am a Gold member with 4250 points. Calculate my discount on a $150 standard order.", "customer_id": "CUST-123", "session_id": "t5"}'
Response:
Based on the discount calculation for your Gold membership:

**Your discount summary:**
- Order total: $150.00
- Points redeemed: 4,000 (worth $40.00)
- Subtotal after points: $110.00
- Gold tier discount: 10% ($11.00)
- **Final total: $99.00**
- Total savings: $51.00
- Points earned from this order: 99
- Remaining points: 349

Your $150 standard order will cost **$99.00** after applying your Gold member 
benefits.
```

### Test 6 — Browser Tool
```
$ agentcore invoke '{"prompt": "Go to https://www.udacity.com and tell me the page title.", "customer_id": "CUST-123", "session_id": "t6"}'
Response:
The page title for https://www.udacity.com is:

**"Learn the Latest Tech Skills; Advance Your Career | Udacity"**
```

### Test 4 — Memory (Session B, cross-session recall)
```
$ agentcore invoke '{"prompt": "Do you remember my name and communication preference?", "customer_id": "CUST-123", "session_id": "s-B"}'
Response:
Yes, I remember your name is Jane Smith and you prefer concise responses without
long explanations.
```

