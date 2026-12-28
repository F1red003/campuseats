# Prompt log — CE-2 and CE-4

## How this lab was executed (honest note)

The user directed an AI coding agent (OpenCode / DeepSeek V4.1 Flash) with
tools approved per action: local shell and Docker for tests, GitHub connector
for branches/PRs/merges, and the user's logged-in Brave session for Jira board
operations. The agent wrote every code file, ran the tests, and opened/merged
every PR. On 2026-12-29, after the user offered their Claude account, the agent
also completed the Claude-web checkpoints in the user's free Claude account via
their authorized browser session: Atlassian connector connected, Project
**CampusEats – Farid ID Aissa** created with `CLAUDE.md` and instruction,
three skills uploaded, and test chats run (`claude-checkpoint-0.png`,
`claude-checkpoint-2.png`; see
[`deliverables/claude-outputs.md`](deliverables/claude-outputs.md)). Claude's
test responses correctly identified the order service/its own DB, loaded
`new-service` for scaffolding, and chose `api-contract-check` before the
order → catalog call.

The two tickets with the richest failure/correction history were **CE-2** and
**CE-4**, so they are logged here.

---

## Ticket CE-2 — List restaurants and a restaurant's menu

### Key prompts

1. **Ticket prompt**
   > Use the work-ticket loop for CE-2 (catalog service, 3 points). Read
   > CLAUDE.md and the ticket acceptance criteria. Tests first for: GET
   > /restaurants, GET /restaurants/{id}/menu incl. available=false items, 404
   > RESTAURANT_NOT_FOUND, 422 for non-integer id, idempotent seed, 100-item
   > menu. Then implement models, idempotent startup seed and routes. Only
   > touch `services/catalog` and its tests.
2. **Contract/review prompt**
   > Check the response models against the gateway/order expectations: fields
   > `id, name, price_centimes, available`, integer centimes, menu route path
   > `/restaurants/{id}/menu`. Report anything that would break a caller.
3. **Verification prompt**
   > Bring the stack up with Docker, call the gateway for the real URL, and
   > show the raw status and body. Do not silently follow redirects.

### What the AI produced

- `Restaurant` and `MenuItem` models, a `CheckConstraint(price_centimes >= 0)`,
  an index on `menu_items.restaurant_id`, and a seed module with two
  restaurants. `Caesar Salad` is seeded with `available=false`.
- `GET /restaurants` and `GET /restaurants/{id}/menu` with OpenAPI summaries,
  `RESTAURANT_NOT_FOUND` and `VALIDATION_ERROR` error codes.
- 8 catalog tests passed (`pytest services/catalog -q`).

### Where it went wrong and how it was corrected

| Failure | Why tests missed it | Correction |
| --- | --- | --- |
| `GET /api/restaurants` through the gateway returned **307 Temporary Redirect** to `/api/restaurants/` | `TestClient` follows redirects by default, so tests passed; the starter gateway only registered `/api/{noun}/{rest:path}` and FastAPI redirected the slash-less URL before forwarding | **CE-7 / PR #8**: added `/api/{noun}` route sharing the existing forward logic; 4 gateway tests use `follow_redirects=False`; live check returned 200 |
| An oversized restaurant id (`999…9`) caused **HTTP 500 text/plain** on Postgres (SQLite `OverflowError` in pytest) | Existing tests only used small/unknown ids; the starter accepts any Python int in a path | **CE-9 / PR #10**: `Path(gt=0, le=2_147_483_647)` on `restaurant_id`; attack tests for oversized/negative/SQLi-like ids; live 422 JSON |
| The first Docker verification script expected the catalog total to be 2000 because the script assumed item 2 was Fries | My own assumption, not the service: item 2 is Veggie Wrap (700) in the seed, so the API's 2400 was correct | Corrected the check to 2400 and re-ran; emphasized checking seed data rather than assuming it |

`api-contract-check` was not yet needed for a cross-service call here, but the
same field/path discipline was applied (no renamed field, integer centimes).

---

## Ticket CE-4 — Create an order; prices come from catalog over REST

### Key prompts

1. **Contract-check prompt (run before any code)**
   > Use the api-contract-check skill for CE-4. The order service will call
   > catalog `GET {CATALOG_URL}/restaurants/{id}/menu` and the gateway will
   > expose `POST /api/orders`. Find every caller/consumer, list what breaks if
   > catalog fields/types change, and list the contract tests to add. Do not
   > write code yet.
2. **Ticket prompt**
   > Implement CE-4 from the Jira acceptance criteria. Tests first: server
   > prices (client `price_centimes`/`total_centimes` ignored), exact integer
   > centimes totals, 404 restaurant/item, 409 unavailable, 503 catalog
   > down/malformed, 422 cart/quantity validation (strict ints, no bool), 401
   > missing/invalid X-User-Id. Then the catalog HTTP client, Order/OrderItem
   > models and `POST /orders`. Only touch `services/order`, its tests and
   > `docs/contract-checks/CE-4.md`.
3. **Docker verification prompt**
   > Rebuild and run compose. Sign up two students, log in, place an order
   > with fake client prices through the gateway, check totals and isolation,
   > and inspect container logs for any crash.

### What the AI produced

- Contract check result: catalog is the only menu producer; gateway already
  maps `POST /api/orders` with JWT and `X-User-Id`; order must validate the
  catalog payload strictly (`id`, `name`, `price_centimes`, `available`), map
  catalog 404 to 404, any transport/5xx/JSON/type error to 503
  `CATALOG_UNAVAILABLE`, and store snapshots so future price changes do not
  rewrite history.
- `services/order/app/catalog.py` strict httpx client; `Order`/`OrderItem`
  models; `POST /orders` with aggregation-free first pass; 33 tests passed.

### Where it went wrong and how it was corrected

| Failure | How it was caught | Correction |
| --- | --- | --- |
| **Docker order container crashed** on startup: `ModuleNotFoundError: No module named 'httpx'`. Tests passed because `httpx` was installed in the local venv as a dev extra | First `docker compose up` + `docker compose logs order`; `POST /api/orders` never reached order | **CE-6 / PR #7**: moved `httpx>=0.27` into `[project] dependencies` in `services/order/pyproject.toml`; rebuild verified container running and health 200 |
| The per-line quantity rule was bypassable: **50 duplicate lines of quantity 50** were accepted (201), and 20+30 of the same item created two lines | Part 5.2 attack test (`test_duplicate_lines_cannot_exceed_max_quantity`, `test_duplicate_lines_are_merged_into_one_line`) failed; confirmed 201 in pytest and live | **CE-8 / PR #9**: aggregate quantities per `menu_item_id` before catalog call; combined >50 returns 422 `VALIDATION_ERROR` with no DB write; duplicates within cap merge into one line; 3 regression tests |
| Huge numeric ids caused **500 / OverflowError** on `GET /orders/{id}` (order) and `GET /restaurants/{id}/menu` (catalog) | Part 5.2 attack tests (`test_oversized_order_id_is_422_not_500`, `test_oversized_restaurant_id_is_422_not_500`) plus live curl against Postgres; psycopg `NumericValueOutOfRange` | **CE-10 / PR #11** for order id, **CE-9 / PR #10** for catalog id: `Path(gt=0, le=2_147_483_647)` returns 422 `VALIDATION_ERROR` before DB access; Docker re-check returned 422 JSON |
| Review found **no pagination on `GET /orders`**, **no idempotency on `POST /orders`**, and **published internal ports trusting `X-User-Id`** | Part 5.1 checklist review and a direct curl to port 8003 with a spoofed header returning 200 | Logged as **CE-11, CE-13, CE-12** with explanation comments; intentionally not fixed within the lab ticket scope |

### What the contract check prevented

- No ad-hoc price lookup was added to the catalog; the existing menu contract
  was reused unchanged.
- The parser rejects wrong catalog shapes instead of silently accepting
  plausible data (e.g. `"price_centimes": "850"` as a string in the mock suite
  returns 503, not a corrupt total).
- Error-code mapping and snapshot tests were written before the route, so the
  happy path was not the only thing tested.
