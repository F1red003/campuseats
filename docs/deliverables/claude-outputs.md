# Claude account verification — observed results

Date: 2026-12-29. Executed in the user's Claude account (Free plan) through
their authorized Brave browser session. Screenshots are in this folder.

## Connector

- Added **Atlassian** as the custom connector with URL
  `https://mcp.atlassian.com/v1/mcp`, authorized through Atlassian OAuth for
  site `f1red-campuseats.atlassian.net` (read/write Jira toolsets).
- Status on the connector page: **Connected to Atlassian**.
- Claude noted the v1 endpoint is deprecated (removal March 2027) and suggests
  switching to `https://mcp.atlassian.com/v2/mcp`; v1 was used because the lab
  specifies it.

## Checkpoint 0 — Claude lists Jira issues

Chat prompt: `List the open issues in Jira project CE.` Follow-up: `Please list
each open issue with its key, summary, and status.`

Claude used the Atlassian connector (`searchJiraIssuesUsingJql`) and answered:

> There are 3 open issues in CE, all bugs in To Do, Medium priority and
> unassigned. Going by its title, I'd take CE-12 first and consider raising its
> priority: a gateway JWT bypass with a spoofed X-User-Id could give access to
> other users' orders.

Follow-up list:

- **CE-11 (To Do):** GET /orders is unbounded: no pagination or limit
- **CE-12 (To Do):** Internal service ports bypass gateway JWT: direct order access with spoofed X-User-Id
- **CE-13 (To Do):** Order creation is not idempotent: retries create duplicate orders

Screenshot: [`claude-checkpoint-0.png`](claude-checkpoint-0.png)

## Project setup — Part 1

- Project name: **CampusEats – Farid ID Aissa**
- Instructions: `Follow CLAUDE.md for every answer.`
- Project context: `CLAUDE.md` uploaded (3.2 kB).

Screenshot: [`claude-project.png`](claude-project.png)

### Memory test chat

Prompt: `Where would you put a new endpoint to list a user's past orders, and
which database would it read?`

Claude answered:

> Put it in the order service (port 8003), as GET /orders in
> services/order/app/routes.py. It reads only the order service's own Postgres
> database.

It also reasoned correctly about gateway forwarding and the bare
`/api/orders` path, filtering by `X-User-Id` without decoding the JWT, using
stored order-line snapshots instead of calling catalog/user DBs (and calling
catalog over REST via `CATALOG_URL` only if restaurant names are needed),
`OrderOut` models, OpenAPI descriptions and isolation tests.

## Skills uploaded — Part 2

Uploaded from `skill-zips/` through Claude Settings → Plugins → New → Upload
plugin (accepts `.zip` containing a `SKILL.md`). The Active plugins list shows:

- **Api contract check** — by you
- **New service** — by you
- **Work ticket** — by you

Screenshot: [`claude-skills-uploaded.png`](claude-skills-uploaded.png)

### Skill C quick test

Prompt: `The order service is about to start calling catalog's menu route over
REST. Which skill should you use first, and what would you check? Do not write
code.`

Claude answered: **Use `api-contract-check` first**, because a new order →
catalog call creates a dependency even when the route itself does not change.
It then listed the exact contract, fields/types/error codes, `CATALOG_URL`
wiring, other callers and gateway/public-route checks, architecture rules
(prices only from catalog, no cross-service DB/code, error format) and catalog
failure tests. Screenshot:
[`claude-skill-c-test.png`](claude-skill-c-test.png)

## Checkpoint 2 — new-service trigger

Prompt: `Create the catalog service from templates/service. Do not build it
yet: first tell me which skill you will use and what files you need from me.`

Claude said **“I’ll use the new-service skill”**, asked for the
`templates/service/` files, `docker-compose.yml`, `CLAUDE.md`, the gateway
routing config and the Jira ticket key, and noted it would run
`api-contract-check` before adding real routes or cross-service calls.
No service was built in the chat.

Screenshot: [`claude-checkpoint-2.png`](claude-checkpoint-2.png)
