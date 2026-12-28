# CE-4 api-contract-check

Contract inspected before coding: **order → catalog** call
`GET {CATALOG_URL}/restaurants/{restaurant_id}/menu` and the new public
`POST /api/orders` contract through the gateway.

| Owner | Caller / consumer | What it uses | What breaks if the change lands | Required change |
| --- | --- | --- | --- | --- |
| catalog | order (new) | `GET /restaurants/{id}/menu` → 200 `[{id, name, price_centimes, available}]`; 404 `RESTAURANT_NOT_FOUND` | None while the existing catalog contract is unchanged. A renamed field, string price or list wrapped in an object would make order's strict parser reject the response as `503 CATALOG_UNAVAILABLE`. | Keep the catalog route unchanged; parse strictly into `CatalogItem`; validate all items before writing the order. |
| gateway | browser/API client | `POST /api/orders` requires `Authorization: Bearer <token>`, strips client `X-User-Id`, forwards to order `/orders` with `X-User-Id` from JWT `sub` | No gateway change needed; route already maps `orders` → `ORDER_URL` and `is_public` is false for POST. | Add gateway-independent tests (order tests set `X-User-Id`); verify through gateway end to end. |
| order | API client | New `POST /orders` body `{restaurant_id:int, items:[{menu_item_id:int, quantity:int}]}` → 201 `OrderOut` | Client-supplied price fields are ignored; unknown restaurant/item → 404; unavailable item → 409; bad quantities/carts → 422; catalog down → 503. | Define these error codes in tests before routes; keep error body `{"error": {"code", "message"}}`. |
| catalog | order | `price_centimes` is integer centimes, `>= 0` | A float or negative price would corrupt totals. | Strict integer validation in `CatalogItem` with `ge=0, le=100_000_000`; snapshot unit price and line total in order DB. |
| notification / events | none yet | No RabbitMQ event is published or consumed by CE-4 | None. CE-7/CE-8 must add `order.created` schema check later. | Out of scope for CE-4. |

## Compatibility plan

- No breaking change to catalog or gateway routes.
- Order service stores its own snapshot (`name`, `unit_price_centimes`,
  `line_total_centimes`, `total_centimes`) so later catalog price changes do not
  rewrite past orders.
- Menu lookup is by restaurant: items from another restaurant are rejected.

## Contract tests added

- Happy path with server-side prices; exact total in centimes.
- Client sends `price_centimes` / `total_centimes` → ignored.
- Unknown restaurant (catalog 404) → 404 `RESTAURANT_NOT_FOUND`.
- Unknown item → 404 `MENU_ITEM_NOT_FOUND`; unavailable item → 409 `ITEM_UNAVAILABLE`.
- Catalog connect error, 500, invalid JSON, wrong shape and wrong field types →
  503 `CATALOG_UNAVAILABLE`.
- Negative/zero/huge quantities, wrong types, empty cart, >50 lines → 422
  `VALIDATION_ERROR`; missing/invalid `X-User-Id` → 401 `UNAUTHORIZED`.
