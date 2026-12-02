"""
Customer Support AI Agent — Starter Code
==========================================
Your task is to complete this file by implementing all sections marked
with # TODO comments.

Reference the project instructions and rubric for guidance.
Work through each section yourself.

Run locally (after filling in config values):
  uv run main.py '{"prompt": "Hello", "customer_id": "CUST-123", "session_id": "s1"}'

Deploy to AgentCore:
  agentcore deploy

Invoke deployed agent:
  agentcore invoke '{"prompt": "Hello", "customer_id": "CUST-123", "session_id": "s1"}'
"""

# ── Imports ───────────────────────────────────────────────────────────────────
# These imports are provided. Do not remove them.
from strands import Agent, tool
from bedrock_agentcore.runtime import BedrockAgentCoreApp
from bedrock_agentcore.memory import MemoryClient
from strands.models import BedrockModel
from strands.tools.mcp.mcp_client import MCPClient
from mcp.client.streamable_http import streamable_http_client
import argparse, json
import os, asyncio, boto3
from strands.hooks import (
    HookProvider, AfterInvocationEvent, HookRegistry, MessageAddedEvent,
)
import logging
import uuid
from typing import Dict
from bedrock_agentcore.tools.code_interpreter_client import code_session
from strands_tools.browser import AgentCoreBrowser


logging.basicConfig(level=logging.WARNING)
logger = logging.getLogger("CSAI_Agent")

# ── TODO 1 — App Initialisation ───────────────────────────────────────────────
# Create a BedrockAgentCoreApp instance.
# This registers the ASGI server for AgentCore deployment.
# There must be exactly one instance per deployment.
#
# Hint: app = BedrockAgentCoreApp()

app = BedrockAgentCoreApp()


# Suppress interactive tool-consent prompts (required in headless deployments).
os.environ["BYPASS_TOOL_CONSENT"] = "true"


# ── TODO 2 — Configuration ────────────────────────────────────────────────────
# Replace the placeholder strings with your actual AWS resource values.
# You collected these in the infrastructure setup section of the project instructions.
#
# GATEWAY_URL format: https://<alias>.gateway.bedrock-agentcore.<region>.amazonaws.com/mcp
# This starter uses an unsigned MCP connection and therefore assumes the
# project Gateway is configured with the NONE authorizer.
# KB_ID       format: 10-character alphanumeric string from the KB console
# REGION:     your AWS region, e.g. "us-east-1"
# MEMORY_ID   format: shown in the AgentCore Memory console

GATEWAY_URL = "https://customersupportgateway-ota5tnymah.gateway.bedrock-agentcore.us-east-1.amazonaws.com/mcp"
KB_ID       = "8BAZHBWPR3"
REGION      = "us-east-1"
MEMORY_ID   = "CustomerSupportMemory-QSu0CYGpw9"


# ── TODO 3 — Model and Clients ────────────────────────────────────────────────
# Create:
#   1. A BedrockModel using model_id "global.amazon.nova-2-lite-v1:0"
#   2. A MemoryClient with region_name=REGION
#   3. A boto3 client for the "bedrock-agent-runtime" service in REGION
#
# Hint: model = BedrockModel(model_id=model_id)

model_id = "global.amazon.nova-2-lite-v1:0"

model = BedrockModel(model_id=model_id)

memory_client = MemoryClient(region_name=REGION)

_bedrock_runtime = boto3.client("bedrock-agent-runtime", region_name=REGION)


# ── TODO 4 — Namespace Helper ─────────────────────────────────────────────────
# Implement get_namespaces() to return a dict mapping strategy type to
# namespace template string.
#
# Steps:
#   1. Call mem_client.get_memory_strategies(memory_id) to get strategy list
#   2. Read the namespace from strategy["namespaceTemplates"][0].
#      For compatibility with older AgentCore responses, fall back to
#      strategy["namespaces"][0] when namespaceTemplates is absent.
#
# Example output:
#   { "SEMANTIC": "cs_agent/{actorId}/facts",
#     "USER_PREFERENCE": "cs_agent/{actorId}/preferences" }

def get_namespaces(mem_client: MemoryClient, memory_id: str) -> Dict:
    """Return a dict mapping strategy type → namespace template string."""
    namespaces = {}
    for strategy in mem_client.get_memory_strategies(memory_id):
        # The field was renamed; older AgentCore responses still return `namespaces`.
        templates = strategy.get("namespaceTemplates") or strategy.get("namespaces") or []
        strategy_type = strategy.get("type") or strategy.get("memoryStrategyType")
        if templates and strategy_type:
            namespaces[strategy_type] = templates[0]
    return namespaces


# ── TODO 5 — Memory Hook ──────────────────────────────────────────────────────
# Implement MemoryHook, a HookProvider subclass that adds long-term memory.
#
# The class needs:
#   __init__(self, actor_id, session_id, memory_client, memory_id)
#     — store all four as instance attributes
#     — call get_namespaces() and store the result as self.namespaces
#
#   retrieve_customer_context(self, event: MessageAddedEvent)
#     — only runs for plain-text user messages (not tool results)
#     — for each strategy namespace, call memory_client.retrieve_memories(
#          memory_id, namespace (formatted with actorId), query, top_k=5)
#     — collect non-empty memory texts tagged with their strategy type
#     — if any memories found, prepend them to the user message as:
#          "Customer Context:\n<memories>\n\n<original_message>"
#
#   save_support_interaction(self, event: AfterInvocationEvent)
#     — walk the message list backwards to find the last plain-text user
#       query and the last assistant response
#     — call memory_client.create_event(memory_id, actor_id, session_id,
#          messages=[(customer_query, "USER"), (agent_response, "ASSISTANT")])
#
#   register_hooks(self, registry: HookRegistry)
#     — register retrieve_customer_context on MessageAddedEvent
#     — register save_support_interaction on AfterInvocationEvent

CONTEXT_HEADER = "Customer Context:"
QUERY_HEADER = "Current customer message:"
CONTEXT_GUIDANCE = (
    "Background recalled from this customer's earlier conversations. Use it only\n"
    "where it bears on the message below. Some of these facts record questions the\n"
    f"customer asked previously; do not answer those. Answer only what follows\n"
    f'"{QUERY_HEADER}".'
)


class MemoryHook(HookProvider):
    """Long-term memory hook for the customer support agent."""

    def __init__(
        self,
        actor_id: str,
        session_id: str,
        memory_client: MemoryClient,
        memory_id: str,
    ):
        self.actor_id = actor_id
        self.session_id = session_id
        self.memory_client = memory_client
        self.memory_id = memory_id
        self.namespaces = get_namespaces(memory_client, memory_id)
        self._last_query = None

    def retrieve_customer_context(self, event: MessageAddedEvent):
        """Retrieve relevant memories and prepend them to the user message."""
        messages = getattr(event.agent, "messages", None)
        if not messages:
            return

        last = messages[-1]
        if last.get("role") != "user":
            return

        content = last.get("content") or []
        # Tool results arrive on the user role too, carrying a toolResult block
        # instead of text. Without this second check the hook fires once per tool.
        if not content or not isinstance(content[0], dict) or "text" not in content[0]:
            return

        query = content[0]["text"]
        if query.startswith(CONTEXT_HEADER):
            return

        # Keep the untouched query. save_support_interaction persists this instead
        # of parsing the block injected below back out of the rewritten message,
        # which would feed extracted memories into themselves.
        self._last_query = query

        blocks = []
        for strategy_type, template in self.namespaces.items():
            namespace = template.replace("{actorId}", self.actor_id).replace(
                "{sessionId}", self.session_id
            )
            try:
                memories = self.memory_client.retrieve_memories(
                    memory_id=self.memory_id,
                    namespace=namespace,
                    query=query,
                    top_k=5,
                )
            except Exception:
                # One strategy still CREATING must not take down the whole turn.
                logger.warning("Memory retrieval failed for %s", namespace, exc_info=True)
                continue

            texts = []
            for memory in memories or []:
                body = memory.get("content") if isinstance(memory, dict) else None
                text = body.get("text") if isinstance(body, dict) else body
                if text and str(text).strip():
                    texts.append(str(text).strip())

            if texts:
                tagged = "\n".join(f"- {text}" for text in texts)
                blocks.append(f"[{strategy_type}]\n{tagged}")

        if blocks:
            context = "\n".join(blocks)
            content[0]["text"] = (
                f"{CONTEXT_HEADER}\n{CONTEXT_GUIDANCE}\n\n{context}\n\n"
                f"{QUERY_HEADER}\n{query}"
            )

    def save_support_interaction(self, event: AfterInvocationEvent):
        """Save the completed turn to memory after the agent responds."""
        messages = getattr(event.agent, "messages", None) or []
        customer_query = None
        agent_response = None

        for message in reversed(messages):
            content = message.get("content") or []
            if not content or not isinstance(content[0], dict) or "text" not in content[0]:
                continue

            text = content[0]["text"]
            role = message.get("role")
            if role == "assistant" and agent_response is None:
                agent_response = text
            elif role == "user" and customer_query is None:
                # retrieve_customer_context rewrote this message in place. Persisting
                # the injected block would feed extracted memories back into themselves.
                customer_query = (
                    self._last_query
                    if text.startswith(CONTEXT_HEADER) and self._last_query
                    else text
                )

            if customer_query and agent_response:
                break

        if not (customer_query and agent_response):
            return

        try:
            self.memory_client.create_event(
                memory_id=self.memory_id,
                actor_id=self.actor_id,
                session_id=self.session_id,
                messages=[(customer_query, "USER"), (agent_response, "ASSISTANT")],
            )
        except Exception:
            logger.warning("Could not persist the interaction to memory", exc_info=True)

    def register_hooks(self, registry: HookRegistry) -> None:  # type: ignore
        """Register both memory callbacks."""
        registry.add_callback(MessageAddedEvent, self.retrieve_customer_context)
        registry.add_callback(AfterInvocationEvent, self.save_support_interaction)


# ── TODO 6 — Knowledge Base Tool ─────────────────────────────────────────────
# Implement search_knowledge_base(query) using the @tool decorator.
#
# Steps:
#   1. Guard: if KB_ID is empty return "Knowledge base not configured."
#   2. Call _bedrock_runtime.retrieve(
#          knowledgeBaseId=KB_ID,
#          retrievalQuery={"text": query}
#      )
#   3. Extract resp["retrievalResults"]; return a message if empty
#   4. Join the text chunks with "\n---\n" and return the result
#
# The docstring is the tool description — the model uses it to decide when
# to call this tool, so keep it clear and accurate.

@tool
def search_knowledge_base(query: str) -> str:
    """
    Search the Amazon product catalog and support knowledge base.
    Use this for product specifications, return policies, warranty
    information, loyalty program details, and order status definitions.

    Args:
        query: The question or topic to search for

    Returns:
        Relevant information retrieved from the knowledge base
    """
    if not KB_ID or KB_ID.startswith("<"):
        return "Knowledge base not configured. Set KB_ID to your Knowledge Base ID."

    try:
        resp = _bedrock_runtime.retrieve(
            knowledgeBaseId=KB_ID,
            retrievalQuery={"text": query},
        )
    except Exception as error:
        # A failed lookup is not an empty one. Say so, or the model fills the gap.
        logger.warning("Knowledge base retrieval failed", exc_info=True)
        return f"Knowledge base lookup failed: {error}"

    results = resp.get("retrievalResults", [])
    if not results:
        return f"No information found in the knowledge base for: {query}"

    chunks = [r["content"]["text"] for r in results if r.get("content", {}).get("text")]
    return "\n---\n".join(chunks)


# ── TODO 7 — Loyalty Discount Tool (Code Interpreter) ────────────────────────
# Implement calculate_loyalty_discount() using the @tool decorator.
#
# The tool must:
#   1. Build a self-contained Python code string that:
#        • Defines earn_rates: {"standard": 1, "device": 2, "fresh": 5}
#        • Defines tier_rates: {"Silver": 0.00, "Gold": 0.10, "Platinum": 0.15}
#        • Calculates points_redeemed (floor to nearest 500, cap at 50% of order)
#        • Calculates tier_discount (applied to subtotal after points)
#        • Calculates final_total, total_savings, points_earned, remaining_points
#        • Prints a JSON result dict
#   2. Execute the code with code_session(REGION).invoke("executeCode", {...})
#      using language="python" and clearContext=True
#   3. Return the first result event as a JSON string
#   4. Include a fallback that computes only the tier discount if the
#      Code Interpreter is unavailable

@tool
def calculate_loyalty_discount(
    loyalty_points: int,
    tier: str,
    order_total: float,
    product_category: str = "standard",
) -> str:
    """
    Calculate the loyalty discount for a customer order using the
    AgentCore Code Interpreter. Runs exact arithmetic in a secure sandbox.

    Args:
        loyalty_points:   Customer's current points balance
        tier:             Customer tier — Silver, Gold, or Platinum
        order_total:      Order total in USD
        product_category: standard, device, or fresh

    Returns:
        Full discount breakdown and final price
    """
    earn_rates = {"standard": 1, "device": 2, "fresh": 5}
    tier_rates = {"Silver": 0.00, "Gold": 0.10, "Platinum": 0.15}

    # These arguments are written by the model from the customer's own words, so
    # they are untrusted input that ends up inside generated source. An unknown
    # value is also a silent 0% discount, so reject rather than default.
    tier_name = str(tier).strip().capitalize()
    category = str(product_category).strip().lower()
    if tier_name not in tier_rates:
        return json.dumps({"error": f"Unknown tier {tier!r}; expected one of {sorted(tier_rates)}."})
    if category not in earn_rates:
        return json.dumps(
            {"error": f"Unknown product category {product_category!r}; expected one of {sorted(earn_rates)}."}
        )

    code = f"""
import json

earn_rates = {json.dumps(earn_rates)}
tier_rates = {json.dumps(tier_rates)}

loyalty_points = {int(loyalty_points)}
tier = {json.dumps(tier_name)}
order_total = {float(order_total)}
category = {json.dumps(category)}

# 100 points buy 1 USD, redeemed in whole blocks of 500, capped at half the order.
affordable = (loyalty_points // 500) * 500
cap_points = int(order_total * 0.5 * 100)
points_redeemed = min(affordable, (cap_points // 500) * 500)
points_value = round(points_redeemed / 100.0, 2)

# Order matters: points come off first, the tier rate applies to what is left.
subtotal = round(order_total - points_value, 2)
tier_rate = tier_rates.get(tier, 0.0)
tier_discount = round(subtotal * tier_rate, 2)
final_total = round(subtotal - tier_discount, 2)

total_savings = round(points_value + tier_discount, 2)
points_earned = int(final_total * earn_rates.get(category, 1))
remaining_points = loyalty_points - points_redeemed + points_earned

print(json.dumps({{
    "tier": tier,
    "order_total": order_total,
    "points_redeemed": points_redeemed,
    "points_value_usd": points_value,
    "subtotal_after_points": subtotal,
    "tier_discount_pct": round(tier_rate * 100, 2),
    "tier_discount_usd": tier_discount,
    "final_total": final_total,
    "total_savings": total_savings,
    "points_earned": points_earned,
    "remaining_points": remaining_points,
}}, indent=2))
"""

    logger.warning("Generated code:\n%s", code)

    try:
        with code_session(REGION) as code_client:
            response = code_client.invoke(
                "executeCode",
                {"code": code, "language": "python", "clearContext": True},
            )
        results = [event["result"] for event in response["stream"]]
        if not results:
            raise RuntimeError("Code Interpreter returned no result events.")
        return json.dumps(results[0])

    except Exception as e:
        # The sandbox is what makes the arithmetic auditable. Without it, answer on
        # the tier alone and label the result, rather than returning a bare number.
        logger.warning("Code Interpreter unavailable, falling back to tier only: %s", e)
        tier_rate = tier_rates[tier_name]
        tier_discount = round(order_total * tier_rate, 2)
        return json.dumps(
            {
                "tier": tier_name,
                "order_total": order_total,
                "points_redeemed": 0,
                "tier_discount_pct": round(tier_rate * 100, 2),
                "tier_discount_usd": tier_discount,
                "final_total": round(order_total - tier_discount, 2),
                "remaining_points": loyalty_points,
                "note": "Code Interpreter unavailable; tier discount only, no points redeemed.",
            },
            indent=2,
        )


SYSTEM_PROMPT = """You are the customer support assistant for an Amazon-style e-commerce platform.

Which tool answers what:
- Gateway order tools (get_order, get_customer_orders, get_customer) — order status,
  tracking numbers, delivery dates and customer records.
- Gateway refund tools — returns, refunds and return labels.
- search_knowledge_base — product specifications, return and warranty policies,
  loyalty programme rules, and order status definitions.
- calculate_loyalty_discount — anything involving points, tiers, discounts or order
  totals. Never work these out yourself; the numbers must come from the tool.
- browser — live web pages the customer links to or asks you to read.

Call a tool before answering any question it covers, and quote the exact figures it
returns. Never invent an order number, a tracking code, a policy detail or a price.

If a tool returns an error or no results, say plainly that the lookup failed and what
you could not retrieve. Do not substitute your own estimate for a tool's answer.

A turn may arrive with recalled context above the customer's message. That context is
background, not a request. Answer the current message and nothing else. Bring a recalled
fact into your reply only when the customer asks for it or when it changes your answer.
Never recap their order status, points balance or past purchases unprompted.

Never call the same tool more than twice for one request. After a second failure, stop
and report which lookup failed instead of retrying."""


# ── TODO 8 — Agent Entrypoint ─────────────────────────────────────────────────
# Implement the invoke() function decorated with @app.entrypoint.
#
# Steps:
#   1. Extract user_input, actor_id, and session_id from the payload
#      (generate a UUID if session_id is missing)
#   2. Instantiate MemoryHook for this actor/session
#   3. Instantiate AgentCoreBrowser(region=REGION)
#   4. Build the tools list: [search_knowledge_base, calculate_loyalty_discount,
#                              agent_core_browser.browser]
#   5. Connect to the Gateway via MCPClient, load gateway_tools, extend tools list
#   6. Create and invoke the Agent with all tools, hooks, and system_prompt
#   7. Return the text from the first content block of the response
#   8. Handle exceptions gracefully

@app.entrypoint
async def invoke(payload, context=None):
    """
    Main handler called by AgentCore for every incoming request.

    Expected payload keys:
      prompt      (str, required) — the customer's message
      customer_id (str, optional) — unique customer identifier
      session_id  (str, optional) — session identifier; generated if absent
    """
    user_input = payload.get("prompt") or "Hello!"
    actor_id = payload.get("customer_id") or "anonymous"
    session_id = payload.get("session_id") or str(uuid.uuid4())

    try:
        memory_hook = MemoryHook(
            actor_id=actor_id,
            session_id=session_id,
            memory_client=memory_client,
            memory_id=MEMORY_ID,
        )
        agent_core_browser = AgentCoreBrowser(region=REGION)

        tools = [
            search_knowledge_base,
            calculate_loyalty_discount,
            agent_core_browser.browser,
        ]

        mcp_client = MCPClient(lambda: streamable_http_client(GATEWAY_URL))
        # The agent has to run inside this block. Leave it and the Gateway session
        # closes, so the model still sees the tools but every call to one fails.
        with mcp_client:
            tools.extend(mcp_client.list_tools_sync())

            agent = Agent(
                model=model,
                system_prompt=SYSTEM_PROMPT,
                tools=tools,
                hooks=[memory_hook],
            )
            result = await agent.invoke_async(user_input)

        return result.message["content"][0]["text"]

    except Exception as error:
        logger.exception("Invocation failed for actor %s", actor_id)
        return f"Sorry, I could not complete that request: {error}"


# ── CLI entry point (do not modify) ──────────────────────────────────────────
def main():
    """Run one invocation from the command line for local testing."""
    parser = argparse.ArgumentParser()
    parser.add_argument("payload", type=str)
    args = parser.parse_args()
    response = asyncio.run(invoke(json.loads(args.payload)))
    print(response)


if __name__ == "__main__":
    app.run()
    # Uncomment the line below and comment app.run() for local CLI testing:
    # main()
