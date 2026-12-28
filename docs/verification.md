# Verification log

Date: 2026-12-28. Environment: Windows, Python 3.14 local venv, Docker Desktop
29.4.3 / Docker Compose v5.1.3. A local `.env` with a random 64-character
`JWT_SECRET` was created and is git-ignored; it is not in the repository.

## Automated tests

Run from each service folder with the repo `.venv`:

| Service | Command | Result |
| --- | --- | --- |
| gateway | `python -m pytest -q` | 15 passed |
| user | `python -m pytest -q` | 11 passed |
| catalog | `python -m pytest -q` | 12 passed |
| order | `python -m pytest -q` | 51 passed |
| **Total** | | **89 passed** |

`python -m ruff check services templates` -> `All checks passed!`
`python -m ruff format --check services templates` -> `46 files already formatted`

## Clean Docker Compose run

`docker compose up --build -d` brings up: gateway (8000), user (8001),
catalog (8002), order (8003), rabbitmq, and one Postgres per service
(user_db, catalog_db, order_db). All containers report running; databases are
healthy. RabbitMQ is started by the starter compose but no event is published
(stretch goals not implemented).

### End-to-end through the gateway (`http://localhost:8000`)

| Check | Request | Observed |
| --- | --- | --- |
| Health | `GET /api/users/health`, `/api/restaurants/health`, `/api/orders/health` | 200, each returns `{"status":"ok","service":"<name>"}` (`user`, `catalog`, `order`) |
| List restaurants (no trailing slash) | `GET /api/restaurants` | 200, 2 seeded restaurants |
| Menu | `GET /api/restaurants/1/menu` | 200, 4 items with integer `price_centimes`; Caesar Salad has `available=false` |
| Unknown restaurant | `GET /api/restaurants/999/menu` | 404 `RESTAURANT_NOT_FOUND` JSON error |
| Signup + login | `POST /api/users/signup`, `POST /api/users/login` | 201, then 200 with Bearer token |
| Order without token | `POST /api/orders` | 401 `UNAUTHORIZED` from gateway; order not called |
| Order with fake client prices | `POST /api/orders` with `total_centimes:1`, `price_centimes:1` on items | 201; server total **2400** = 2×850 + 700 from catalog; item unit prices 850 and 700 |
| History | `GET /api/orders` (user A) | 200, only user A's order with items and status `CREATED` |
| One order | `GET /api/orders/{id}` (user A) | 200, matches created order |
| Isolation | `GET /api/orders` and `/api/orders/{id}` as user B | 200 `[]`; 404 `ORDER_NOT_FOUND` for user A's id |
| Unavailable item | `POST /api/orders` with menu item 4 | 409 `ITEM_UNAVAILABLE` |
| Unknown menu item | `POST /api/orders` with menu item 77 | 404 `MENU_ITEM_NOT_FOUND` |
| Unknown restaurant | `POST /api/orders` restaurant 999 | 404 `RESTAURANT_NOT_FOUND` |
| Negative quantity | `POST /api/orders` quantity -1 | 422 `VALIDATION_ERROR` JSON |

### 100-item menu timing (local Docker)

A temporary restaurant (id 900) with 100 menu items was inserted in
`catalog_db`, then `GET /api/restaurants/900/menu` was called 10 times through
the gateway. All responses were 200 with 100 items; latency **min 17.8 ms, avg
20.9 ms, max 25.0 ms** (budget 200 ms). The temporary rows were deleted after
the measurement (restaurant id 900 and its 100 items). Seeded restaurant id 1
(4 items) measured ~18 ms.

### Fix verification in Docker/Postgres

| Bug | Before | After fix |
| --- | --- | --- |
| CE-6 | `order-1` exited 1: `ModuleNotFoundError: No module named 'httpx'` | order running; `/api/orders/health` 200; order flow 201 |
| CE-7 | `GET /api/restaurants` and `POST /api/orders` returned 307 to trailing-slash URL | no redirect: restaurants 200, orders 201 / 401 without token, history 200 |
| CE-8 | 50 duplicate lines × quantity 50 accepted (201) | 422 `VALIDATION_ERROR` "total quantity for menu item 1 must be at most 50."; 20+30 merged into one line of 50, total 42500 |
| CE-9 | `GET /api/restaurants/99999999999999999999999999999/menu` -> 500 text/plain, psycopg `NumericValueOutOfRange` | 422 JSON `VALIDATION_ERROR` |
| CE-10 | `GET /api/orders/99999999999999999999999999999` with token -> 500 text/plain, psycopg `NumericValueOutOfRange` | 422 JSON `VALIDATION_ERROR` |

### Attack tests before fixes (Part 5.2)

`services/order/tests/test_attacks.py` and `services/catalog/tests/test_attacks.py`
were run against the code before CE-8/CE-9/CE-10 were fixed:

- order: 3 failed, 3 passed — duplicate quantity cap, duplicate merge, oversized order id.
- catalog: 1 failed, 2 passed — oversized restaurant id.
- Failures showed SQLite `OverflowError` for the oversized ids and 201 for the
  duplicate-line cart; the same oversized ids were independently confirmed as
  HTTP 500 in Docker/Postgres. After the fixes all attack tests pass.

## Claude web checkpoints (verified 2026-12-29)

Completed in the user's free Claude account through the authorized Brave
session; see `docs/deliverables/claude-outputs.md` and the screenshots in
`docs/deliverables/`:

- Atlassian custom connector connected (`https://mcp.atlassian.com/v1/mcp`);
  Claude listed open Jira issues CE-11, CE-12, CE-13 (`claude-checkpoint-0.png`).
- Project **CampusEats – Farid ID Aissa** with `CLAUDE.md` uploaded (3.2 kB)
  and instruction “Follow CLAUDE.md for every answer.” The memory test
  correctly answered: order service, its own Postgres database
  (`claude-project.png`).
- Three skills Active: New service, Work ticket, Api contract check
  (`claude-skills-uploaded.png`). `new-service` was named for the catalog
  scaffold test (`claude-checkpoint-2.png`), and `api-contract-check` was chosen
  first for the order → catalog call test (`claude-skill-c-test.png`).

## What is not verified here

- Stretch goals CE-7/CE-8 from the lab (order.created event and notification
  service) are not implemented. RabbitMQ is up but idle.
- Known open defects logged in Jira: CE-11 (unbounded order history), CE-12
  (internal service ports + trusted X-User-Id), CE-13 (no order idempotency).
