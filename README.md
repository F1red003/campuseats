# CampusEats

A food-ordering app for a university campus, built as microservices: browse
restaurant menus, place orders, get a confirmation.

```
client ──► gateway (8000) ──► user (8001)          ──► user_db
                          ├─► catalog (8002)       ──► catalog_db
                          ├─► order (8003)         ──► order_db
                          └─► notification (8004)  ──► notify_db    (stretch, not built)
                                     ▲
              order ── order.created ─┘  via RabbitMQ                  (stretch, not built)
```

## What is here

| Path | What it is |
| --- | --- |
| `services/gateway/` | Checks the JWT and forwards `/api/<noun>/...` to the right service |
| `services/user/` | Signup, login and JWT issuing — a complete example service |
| `services/catalog/` | Restaurants and menus: `GET /restaurants`, `GET /restaurants/{id}/menu` (port 8002) |
| `services/order/` | Cart/orders: `POST /orders`, `GET /orders`, `GET /orders/{id}`; prices come from catalog over REST (port 8003) |
| `templates/service/` | The starting point for every new service |
| `skills/` | Claude skills: `new-service`, `work-ticket`, `api-contract-check` |
| `docs/ticket-template.md` | How to write a Jira ticket for this project |
| `docs/contract-checks/CE-4.md` | Contract check done before changing the order → catalog call |
| `docs/contract-checks/README.md` | How `api-contract-check` was applied |
| `docs/verification.md` | Docker end-to-end verification results |
| `docs/metrics.md` | Lab 5.3 metrics table |
| `docs/prompt-log.md` | Prompt log for CE-2 and CE-4 |
| `docs/reflection.md` | One-page reflection |
| `docs/deliverables/` | Jira board screenshot/CSV, Claude account prompt pack, skill zips |
| `CLAUDE.md` | Architecture and conventions; load it into your Claude Project |
| `docker-compose.yml` | Gateway, services, one Postgres per service, RabbitMQ |
| `Makefile` | `install`, `test`, `lint`, `format`, `up`, `down`, `logs` |

## Set up

You need Git, Python 3.12+, Docker Desktop and `make`
(on Windows, use Git Bash or WSL).

```bash
git clone https://github.com/F1red003/campuseats.git
cd campuseats
cp .env.example .env          # then put a random string in JWT_SECRET
python -m venv .venv
source .venv/bin/activate     # Windows PowerShell: .venv\Scripts\Activate.ps1
make install
make test                     # all tests should pass
make up                       # builds and starts everything in Docker
```

Then open <http://localhost:8000/api/users/health>. You should see
`{"status":"ok","service":"user"}`. The other health routes are
<http://localhost:8000/api/restaurants/health> and
<http://localhost:8000/api/orders/health>.

On Windows without `make`, run each service's tests from its folder:
`cd services/order; python -m pytest -q`, and `python -m ruff check services templates`
from the repo root. The `make` targets work in Git Bash/WSL.

## Try the API

```bash
# browse the catalog (public)
curl localhost:8000/api/restaurants
curl localhost:8000/api/restaurants/1/menu

# create an account and log in
curl -X POST localhost:8000/api/users/signup \
  -H 'Content-Type: application/json' \
  -d '{"email":"amina@campus.edu","name":"Amina","password":"s3cret-pass"}'

TOKEN=$(curl -s -X POST localhost:8000/api/users/login \
  -H 'Content-Type: application/json' \
  -d '{"email":"amina@campus.edu","password":"s3cret-pass"}' \
  | python -c "import sys,json;print(json.load(sys.stdin)['access_token'])")

# call a protected route
curl localhost:8000/api/users/me -H "Authorization: Bearer $TOKEN"

# place an order: names and prices come from catalog, never from this body
curl -X POST localhost:8000/api/orders \
  -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
  -d '{"restaurant_id":1,"items":[{"menu_item_id":1,"quantity":2},{"menu_item_id":2,"quantity":1}]}'

# order history and one order with its status
curl localhost:8000/api/orders -H "Authorization: Bearer $TOKEN"
curl localhost:8000/api/orders/1 -H "Authorization: Bearer $TOKEN"
```

Each service serves interactive docs at `/docs`: <http://localhost:8001/docs>
(user), <http://localhost:8002/docs> (catalog), <http://localhost:8003/docs>
(order). These ports are for local development only; in a deployment only the
gateway should be published (see CE-12 in the Jira board).

## How requests flow

- The gateway forwards `/api/<noun>` and `/api/<noun>/<path>` to
  `<service>/<noun>` and `<service>/<noun>/<path>` without a redirect, and
  `/api/<noun>/health` to `<service>/health`.
- `POST /api/users/signup`, `POST /api/users/login`, every
  `GET /api/restaurants/...` and every `/health` are public. Everything else
  needs `Authorization: Bearer <token>`.
- The gateway removes any `X-User-Id` header sent by the client and sets it
  from the token. Services read `X-User-Id` to know who is calling.
- A service that is not running yet answers `503 SERVICE_UNAVAILABLE` through
  the gateway.
- The order service calls catalog directly via `CATALOG_URL` (never through the
  gateway and never through catalog's database) and stores its own price
  snapshot in `order_db`.
- Error bodies are `{"error": {"code", "message"}}` with UPPER_SNAKE_CASE codes.

## Catalog seed data

A clean `docker compose up` seeds the catalog once (idempotent) with two
restaurants:

- **Campus Grill** (id 1): Classic Burger 850, Veggie Wrap 700, Fries 300, Caesar Salad 650 (`available=false`)
- **Pasta Piazza** (id 2): Margherita Pizza 950, Penne Arrabbiata 800, Tiramisu 450

Prices are integer centimes.

## Troubleshooting

- **`JWT_SECRET` error on `make up`:** you have not created `.env`
  (`cp .env.example .env`).
- **Port already in use:** another program uses 8000, 8001 or 5432/5672;
  stop it or change the left-hand port in `docker-compose.yml`.
- **Code changes do not show up in Docker:** run `make up` again; it rebuilds.
- **Start from a clean database:** `docker compose down -v` deletes the
  database volumes.
- **`ModuleNotFoundError` in a container:** runtime imports must be listed in
  `[project] dependencies` in that service's `pyproject.toml`, not only in dev
  extras (see Jira CE-6).
- **Jira board:** <https://f1red-campuseats.atlassian.net/jira/software/projects/CE/boards/1>
  (export and screenshot in `docs/deliverables/`).
