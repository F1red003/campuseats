# Contract checks

`skills/api-contract-check/SKILL.md` is run before changing any route or event
that crosses a service boundary. For CE-4 (order → catalog menu lookup) the
findings were recorded in [`CE-4.md`](CE-4.md) and posted as a comment on the
Jira ticket before coding started.

Summary of what it changed in the implementation:

- Order calls `CATALOG_URL/restaurants/{id}/menu` directly, never the gateway.
- Catalog's response is parsed strictly; renamed fields, string prices or a
  wrapped list are rejected as `503 CATALOG_UNAVAILABLE` instead of corrupting
  orders.
- Catalog `404 RESTAURANT_NOT_FOUND` maps to order's 404
  `RESTAURANT_NOT_FOUND`; transport errors, 5xx and malformed JSON map to
  `503 CATALOG_UNAVAILABLE`.
- Names and prices are stored on order lines as snapshots, so later catalog
  changes do not rewrite history.
- Gateway did not need a contract change for `POST /api/orders`; the missing
  noun-root route found during Docker verification was fixed separately as
  CE-7.
