---
name: api-contract-check
description: Check cross-service API and event contracts before changing any CampusEats route or event. Use whenever a ticket adds, edits or removes a REST route, request or response field, status code, error code, or RabbitMQ event payload (for example an order -> catalog call in CE-4 or an order.created event). The skill finds every caller and consumer across the gateway and services, lists exactly what would break, and asks for confirmation before any code is written.
---

A contract is anything another service or the gateway depends on: method,
path, query or path parameters, request fields and their types, response
fields and their types, status codes, error codes, and event names or payload
fields. Before changing any of these, do the following.

1. Read the ticket and `CLAUDE.md`. Write down the exact contract that will
   change: method, path, request/response fields, status codes, error codes
   and event payloads. If the ticket does not state one of these, STOP and
   ask the user.
2. Ask the user to attach the current versions of: `services/gateway/app/main.py`,
   `docker-compose.yml`, the changed service's `app/routes.py` and `app/models.py`,
   and every service that calls or consumes the contract. If a GitHub
   connector is available, instead read the repository files through it and
   say which files you read. Do not guess file contents.
3. Find every caller and consumer of the contract:
   - clients through the gateway (method, path, whether it is in
     `PUBLIC_ROUTES` / `PUBLIC_GET_NOUNS`, and the forwarded path);
   - other services calling it over REST via their environment URL
     (for example the order service calling catalog's menu route through
     `CATALOG_URL`);
   - publishers and consumers of the related RabbitMQ event on exchange
     `campuseats.events`.
4. Produce a table with columns: Owner, Caller/consumer, What it uses
   (method/path/fields/status/error/event schema), What breaks if the change
   lands, and Required change. Include changes to tests and docs.
5. Check the architecture rules from `CLAUDE.md`: no service reads another
   service's database or imports its code; the order service takes prices only
   from catalog; the gateway maps `/api/<noun>/...` to `/<noun>/...`; error
   bodies are `{"error": {"code", "message"}}` with UPPER_SNAKE_CASE codes.
6. State compatible alternatives (keep old field, additive field, versioned
   route) and list the contract tests to add: happy path, every new error
   case, and at least one test for a catalog/upstream failure mode.
7. Do not write or output any code yet. Ask the user to approve the findings
   and the plan. If working on a Jira ticket and the Atlassian connector is
   available, post the findings table as a comment on the ticket before
   continuing.
