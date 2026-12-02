# Reflection

## The design decision

`calculate_loyalty_discount` writes a Python program and runs it in the Code Interpreter
sandbox. The tier and the product category arrive as tool arguments, which means the model
wrote them from whatever the customer typed, and they end up inside source we are about to
execute. We validate both against allowlists and return an error for anything unknown, and
every value that reaches the template goes through `json.dumps`.

Rejecting instead of defaulting fixed a second problem we had not noticed.
`tier_rates.get(tier, 0.0)` turned a misspelled tier into a silent 0% discount, so a Gold
member would have paid full price and nothing anywhere would have logged it. The sandbox
proves the arithmetic ran. It says nothing about whether the inputs were right.

## The challenge, and the log that solved it

Test 6 failed and the agent reported timeouts and session errors. CloudWatch reported
`playwright/driver/node: error while loading shared libraries: libatomic.so.1`. Playwright
ships its own Node binary and the runtime image does not carry that library. We were on
`direct_code_deploy`, which generates no Dockerfile, so there was nothing to patch. We
reconfigured the agent as a container deployment and installed `libatomic1` in the
generated Dockerfile, above the line where the image switches to its non-root user.
CodeBuild then stopped during PROVISIONING until we dropped the compute type to
`BUILD_GENERAL1_SMALL`.

That is the lesson we kept relearning on this project. The agent's account of its own
failure is a guess. The log is the evidence.

## What we would change for production

Three defaults would stop us shipping this. `invoke()` reads `actor_id` from
`payload.get("customer_id")`, so the caller picks whose memories to load, and the namespace
is the only thing separating one customer from another. The Gateway is created with
`authorizerType: NONE`; we checked with curl that an unauthenticated `initialize` returns
HTTP 200, so the URL is the credential. Observability is on by default, which sends OTEL
span bodies, prompts and retrieved memories included, to CloudWatch under whatever
retention the log group happened to get.

None of the three took any work to create. They are what you get if you do not choose
otherwise.
