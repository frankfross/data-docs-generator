# retail_warehouse — data documentation

Small retail warehouse: customers place orders, each order has line items. This file is the documentation source of truth — the Markdown docs are generated from it, never edited by hand.

**3 tables · 13 columns · 100.0% of columns documented**

| Table | Grain | Owner | Columns | Documented |
|---|---|---|---|---|
| [`dim_customer`](#dim_customer) | one row per customer | data-team | 4 | 4/4 |
| [`fact_order`](#fact_order) | one row per order | data-team | 4 | 4/4 |
| [`fact_order_item`](#fact_order_item) | one row per order line | data-team | 5 | 5/5 |

## Relationships

```mermaid
erDiagram
    dim_customer ||--o{ fact_order : "customer_id"
    fact_order ||--o{ fact_order_item : "order_id"
```

## `dim_customer`

One row per registered customer, current attributes only.

**Grain:** one row per customer · **Owner:** data-team · **Tags:** `dimension`

| Column | Type | Constraints | Description | Example |
|---|---|---|---|---|
| `customer_id` | INTEGER | PK, not null | Surrogate key assigned at signup. | 10482 |
| `email` | TEXT | unique, not null | Login email; also used for order receipts. `pii` | ada@example.com |
| `country_code` | TEXT | — | ISO 3166-1 alpha-2 country of residence. | US |
| `signed_up_at` | TIMESTAMP | not null | When the account was created, UTC. | — |

## `fact_order`

One row per completed checkout.

**Grain:** one row per order · **Owner:** data-team · **Tags:** `fact`

| Column | Type | Constraints | Description | Example |
|---|---|---|---|---|
| `order_id` | INTEGER | PK, not null | Order identifier shown to the customer. | 900123 |
| `customer_id` | INTEGER | not null | Customer who placed the order. | — |
| `ordered_at` | TIMESTAMP | not null | Checkout completion time, UTC. | — |
| `total_usd` | DECIMAL(10,2) | not null | Amount charged, after discounts, before tax. | 59.98 |

**Relationships**

- `fact_order.customer_id` → `dim_customer.customer_id`

## `fact_order_item`

Line items belonging to an order.

**Grain:** one row per order line · **Owner:** data-team · **Tags:** `fact`

| Column | Type | Constraints | Description | Example |
|---|---|---|---|---|
| `order_item_id` | INTEGER | PK, not null | Surrogate key for the line item. | — |
| `order_id` | INTEGER | not null | Order this line belongs to. | — |
| `sku` | TEXT | not null | Stock-keeping unit of the purchased product. | SKU-4410 |
| `quantity` | INTEGER | not null | Units purchased; always >= 1. | — |
| `unit_price_usd` | DECIMAL(10,2) | not null | Price per unit at purchase time, before discounts. | — |

**Relationships**

- `fact_order_item.order_id` → `fact_order.order_id`
