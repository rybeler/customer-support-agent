# Reflection

## A design decision: validating tool arguments before they become source code

`calculate_loyalty_discount` builds a Python program and runs it in the Code Interpreter
sandbox. The tier and product category arrive as tool arguments the model wrote from the
customer's own words, which makes them untrusted input that ends up inside generated
source. I validate both against allowlists and reject unknown values instead of
interpolating them, and every value that reaches the template goes through `json.dumps`.

Rejecting rather than defaulting also removed a quieter bug. `tier_rates.get(tier, 0.0)`
turned a mistyped tier into a silent 0% discount, so a Gold member would have paid full
price with no error recorded anywhere. The sandbox certifies the arithmetic. It says
nothing about whether the inputs or the formula were right.

## A challenge: the browser tool died on a missing shared library

Test 6 failed and the agent reported timeouts and session errors. CloudWatch said
something else: `playwright/driver/node: error while loading shared libraries:
libatomic.so.1`. Playwright ships its own Node binary and the runtime image lacked that
library. The `direct_code_deploy` path generates no Dockerfile, so there was nothing to
patch — the fix was switching to a container deployment and installing `libatomic1` before
the image drops to its non-root user. CodeBuild then stopped during PROVISIONING until I
lowered the compute type to `BUILD_GENERAL1_SMALL`.

The lesson I kept relearning all project: the agent's account of its own failure is a
guess, and the raw log is the evidence.

## Extending this for production

Three defaults would stop me shipping it. The entrypoint reads `actor_id` from
`payload.get("customer_id")`, so the caller chooses whose memories to load; that id has to
come from a verified identity, because the namespace is the only boundary between
customers. The Gateway is configured with `authorizerType: NONE`, so anyone holding the
URL holds the tools. And observability is on by default, which means OTEL span bodies
carry prompts and retrieved memories into CloudWatch under whatever retention the log
group happens to have.

Each of those is a one-line default that becomes a disclosure the moment real customers
exist.
