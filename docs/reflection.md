# Reflection — CampusEats lab

**Farid ID Aissa — 2026-12-28**

This lab was executed with an AI coding agent (OpenCode / DeepSeek V4.1 Flash)
directed through tickets, with the user approving each tool category. The
agent wrote the code, ran pytest/ruff/Docker and maintained GitHub PRs and the
Jira board. On 2026-12-29 the Claude-web checkpoints were also completed inside
the user's free Claude account through their authorized browser session:
Atlassian connector connected, Project created with `CLAUDE.md`, three skills
uploaded and tested, and Checkpoint 0/2 screenshots captured. That split
matters for this reflection: the failures below are real AI-agent failures, not
textbook examples.

**1. Which ticket did the AI finish best, and what made that possible?**
CE-5 (order history and status). Its acceptance criteria were local to one
service, named every field and error code, and arrived after CE-4 had already
established the price-snapshot model. The first implementation passed all
eight new tests with only a formatting change: caller isolation, newest-first
ordering, 404 for another user's order, 401 for a missing/invalid
`X-User-Id`, and proof that history never calls catalog. The ticket was easy
to finish well because it had no cross-service boundary and its "done" was
mechanically testable. The contrast with CE-4 is the lesson: the fewer hidden
integration assumptions, the more reliable the generated code.

**2. A moment the AI produced plausible but wrong code. How was it caught?**
CE-4 is the clearest case. Thirty-three tests passed locally and the order
service looked complete, yet `docker compose up` showed `order-1` exiting with
`ModuleNotFoundError: No module named 'httpx'`. The code imported `httpx` at
runtime, but the template's `pyproject.toml` listed it only as a dev extra;
pytest had it installed, the container did not. The Docker smoke test on the
real gateway caught it and CE-6 fixed the dependency. The same pattern
repeated inside the business logic: per-line validation looked correct and all
tests were green, but 50 duplicate cart lines of quantity 50 were accepted
(2,500 units of one item), and oversized numeric ids returned 500/`OverflowError`
instead of a JSON 422. Those were caught only when I switched from checking
"does the happy path work?" to adversarial tests (CE-8, CE-9, CE-10). Plausible
code was not the same as correct code; running it in its real environment and
attacking it was what exposed the gap.

**3. Which skill saved the most time? Which one did the AI ignore, and why?**
`api-contract-check` saved the most. Before writing CE-4 we listed the catalog
menu contract, every consumer, failure mapping and test cases; that turned
catalog's `price_centimes` into a strict integer parser, gave explicit
404/503 mappings, and led to storing price snapshots so later menu changes do
not rewrite history. `new-service` saved time on consistency (CE-1, CE-3).
`work-ticket` was the one whose procedure was partly ignored: tickets were
created and moved through In Progress → In Review → Done around the commits
rather than the agent literally stopping at the clarification and plan gates
with a human reply. The artifacts exist, but that ceremony was compressed.
That is a real loss: a plan gate might have forced someone to ask "where does
httpx come from in the container?" before the PR.

**4. Where would I refuse to vibe-code in a real company?**
Payments and anything that moves money, authentication and token/secret
handling, data migrations, and network/trust boundaries. This lab showed why.
Order creation is not idempotent (CE-13), so a retried request can create a
duplicate; imagine that on a card charge. The compose file publishes the order
port on all interfaces and the service trusts `X-User-Id` by design (CE-12),
so a direct request with a spoofed header returned another student's orders
without any token. Those are architecture and threat-model decisions. AI can
draft code and tests, but a human must own the invariants, the failure modes,
the migration rollback plan and the sign-off.

**5. Could a new teammate take over using only CLAUDE.md, the skills and Jira?
What is missing?**
Mostly yes. CLAUDE.md states routing, ownership, money, naming and logging
rules; the three skills capture scaffolding, the ticket loop and contract
checks; Jira has 15 tickets with descriptions, PR links, test evidence and
explanation comments for the three open bugs (CE-11..CE-13). README, the
verification log, the contract-check document and the prompt log cover how to
run and verify the system. What is missing: the Claude Project and connector
configuration is account-bound and not exported; `.env`/secret rotation steps
are only in the README; there is no ADR for why RabbitMQ/notification stretch
goals were skipped or for the status enum; there are no CI branch-protection or
deployment notes; and nothing records the human approval moments. Also, the
work-ticket human gates need to be enforced by process, not trusted to the
agent.
