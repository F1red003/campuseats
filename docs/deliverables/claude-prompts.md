# Claude account steps — prompt pack

> **Status 2026-12-29:** these steps were executed in the user's free Claude
> account through their authorized Brave browser session. The results and
> screenshots are recorded in [`claude-outputs.md`](claude-outputs.md)
> (`claude-checkpoint-0.png`, `claude-checkpoint-2.png`, `claude-project.png`,
> `claude-skills-uploaded.png`, `claude-skill-c-test.png`). The prompts below
> remain as the reproducible checklist.

The coding, tests, Docker verification, GitHub PRs and Jira board were completed
with the AI coding agent. The steps below are the ones that were clicked
inside the **user's free Claude account** (`claude.ai`).
Repo: <https://github.com/F1red003/campuseats> · Jira:
<https://f1red-campuseats.atlassian.net/jira/software/projects/CE/boards/1>

## Part 0 — Connect Claude to Jira

1. Claude → Settings → Connectors → find **Atlassian** and connect it; sign in
   with the Jira site `f1red-campuseats.atlassian.net`.
   If it is not listed, add the custom connector URL
   `https://mcp.atlassian.com/v1/mcp`.
2. Open a new chat and send:

   > List the open issues in Jira project CE.

   Expected: Claude lists **CE-11, CE-12, CE-13** (To Do). It should also see
   CE-1..CE-10, CE-14 and CE-15 as Done.
3. **Checkpoint 0:** take a screenshot of Claude's reply listing the issues and
   save it as `docs/deliverables/claude-checkpoint-0.png`.

Optionally connect GitHub the same way so Claude can read the repository.

## Part 1 — Claude Project with CLAUDE.md

1. Create a Project named **CampusEats – Farid ID Aissa**.
2. Upload the repo's root `CLAUDE.md` to the Project knowledge.
3. Add the Project instruction: `Follow CLAUDE.md for every answer.`
4. Start a new chat **inside the project** and send:

   > Where would you put a new endpoint to list a user's past orders, and
   > which database would it read?

   Correct answer: the **order service**, reading its own **order_db**
   (never user_db/catalog_db). If Claude proposes a cross-service query,
   re-upload the updated CLAUDE.md and ask again.

## Part 2 — Upload three skills and test them

Upload these zip files from `docs/deliverables/skill-zips/` under Claude
Settings → Customize / Plugins → Skills:

- `new-service.zip` (skill A, from the starter repo)
- `work-ticket.zip` (skill B, from the starter repo)
- `api-contract-check.zip` (skill C, authored in this lab)

Then in a new chat send:

> We need to create the catalog service from templates/service. Which skill
> applies, and what would you do first? Do not write code yet.

Expected: Claude names the **new-service** skill and asks for
`templates/service/` and `docker-compose.yml`. Do not build anything.

Then test skill C:

> The order service is about to start calling catalog's menu route over REST.
> Which skill should you use first, and what would you check?

Expected: Claude names **api-contract-check** and lists callers/consumers,
fields, status codes, error codes and what would break.

**Checkpoint 2:** screenshot the chat naming `new-service` and the uploaded
skills list; save as `docs/deliverables/claude-checkpoint-2.png`.

## Part 3 — Ticket review with Claude (optional evidence)

In a fresh chat in the project (with Atlassian connector):

> Read CLAUDE.md. Review the Jira tickets in project CE against the template in
> docs/ticket-template.md and INVEST. Maximum 5 points each. Point out any weak
> acceptance criteria and suggest concrete rewrites, but do not edit the
> tickets.

Paste Claude's answer into `docs/deliverables/claude-review-notes.md`. The
actual CE-1..CE-5 tickets already exist on the board and are linked to PRs.

## Part 4 — work-ticket skill check (read-only)

In a fresh chat in the project:

> Use the work-ticket skill on CE-4. The implementation is already merged in
> PR #5 and the ticket is Done. Review the ticket description, the PR and the
> acceptance criteria, and tell me which criteria are covered by tests and
> whether anything is missing. Do not change any issue.

This shows the skill's clarification/plan discipline without redoing work.

## Part 5 — Attacker and reviewer prompts

For the attacker exercise, attach the files from `services/order`:
`app/main.py`, `app/routes.py`, `app/catalog.py`, `app/models.py`, `app/db.py`,
`app/errors.py`, and `tests/test_attacks.py` only if you want to compare
afterwards. Then send the lab prompt:

> I've attached the files from services/order. List five ways a malicious
> client could get food for free or crash the service. For each, write a
> failing test.

The repo already contains the executed attack suite in
`services/order/tests/test_attacks.py` and `services/catalog/tests/test_attacks.py`;
compare Claude's list with it (duplicate lines, fake prices, oversized ids,
boolean/string quantities, negative ids).

For the review exercise, connect GitHub or attach the changed files and send:

> Review merged PR #3 (CE-2) and PR #5 (CE-4) against this checklist: tests
> assert acceptance criteria; no cross-service DB/code access; order prices
> only from catalog; passwords hashed and secrets from env; input validation on
> every endpoint; error format matches CLAUDE.md; no dead code/unused deps;
> event schemas match. List findings with file and line.

## Chaos note

The stretch event flow was not built (no `order.created` consumer), so stopping
RabbitMQ changes nothing: order creation does not depend on RabbitMQ. Do not
claim an event-loss test was run.
