# Deliverables map

| # | Deliverable | Where |
| --- | --- | --- |
| 1 | GitHub repo with catalog + order services, `CLAUDE.md` and three skills | <https://github.com/F1red003/campuseats> — `services/catalog`, `services/order`, `CLAUDE.md`, `skills/new-service`, `skills/work-ticket`, `skills/api-contract-check` |
| 2 | Jira board screenshot/export, every ticket done or explained | [`jira-board.png`](jira-board.png) · [`jira-board-export.csv`](jira-board-export.csv) · board <https://f1red-campuseats.atlassian.net/jira/software/projects/CE/boards/1> |
| 3 | Prompt log for two tickets | [`../prompt-log.md`](../prompt-log.md) (CE-2 and CE-4, incl. AI failures, bug tickets and corrections) |
| 4 | One-page reflection | [`../reflection.md`](../reflection.md) (five lab questions) |

## Supporting evidence

- [`../verification.md`](../verification.md) — Docker/Postgres end-to-end
  results, 100-item menu latency, before/after fix checks, attack-test run.
- [`../metrics.md`](../metrics.md) — Lab 5.3 metrics table and PR traceability.
- [`../contract-checks/CE-4.md`](../contract-checks/CE-4.md) — output of the
  `api-contract-check` skill before CE-4.
- [`claude-prompts.md`](claude-prompts.md) — exact prompts for the user's
  Claude account checkpoints (Parts 0–5) and which screenshots to save.
- [`skill-zips/`](skill-zips) — uploadable `new-service.zip`,
  `work-ticket.zip`, `api-contract-check.zip`.

## Board state

- **Done:** CE-1..CE-10, CE-14, CE-15.
- **Explained in a ticket comment (left in To Do, not fixed in lab scope):**
  CE-11 (unbounded order history), CE-12 (internal ports + spoofable
  `X-User-Id`), CE-13 (no idempotency on order creation).

## User-side Claude checkpoints

The Claude account actions cannot be done by the coding agent; follow
[`claude-prompts.md`](claude-prompts.md) and save the two screenshots as
`claude-checkpoint-0.png` and `claude-checkpoint-2.png` in this folder.
