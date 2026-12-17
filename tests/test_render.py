from data_docs_generator import parse_schema, render_schema
from data_docs_generator.render import render_mermaid_er, render_table

SCHEMA = parse_schema(
    {
        "name": "shop",
        "description": "A tiny shop.",
        "tables": [
            {
                "name": "customers",
                "description": "Buyers.",
                "owner": "data-team",
                "grain": "one row per customer",
                "columns": [
                    {
                        "name": "customer_id",
                        "type": "INTEGER",
                        "primary_key": True,
                        "nullable": False,
                        "description": "PK | with a pipe",
                        "example": "7",
                    },
                    {"name": "email", "type": "TEXT", "tags": ["pii"]},
                ],
            },
            {
                "name": "orders",
                "columns": [
                    {"name": "order_id", "type": "INTEGER", "description": "PK."},
                    {"name": "customer_id", "type": "INTEGER", "description": "Buyer."},
                ],
                "foreign_keys": [
                    {"column": "customer_id", "references": "customers.customer_id"}
                ],
            },
        ],
    }
)


def test_render_has_overview_and_coverage():
    md = render_schema(SCHEMA)
    assert md.startswith("# shop — data documentation")
    assert "2 tables · 4 columns · 75.0% of columns documented" in md
    assert "| [`customers`](#customers) | one row per customer | data-team | 2 | 1/2 |" in md


def test_render_table_escapes_pipes_and_marks_undocumented():
    md = render_table(SCHEMA.table("customers"))
    assert "PK \\| with a pipe" in md
    assert "_undocumented_" in md
    assert "`pii`" in md
    assert "PK, not null" in md


def test_render_relationships_and_mermaid():
    md = render_schema(SCHEMA)
    assert "- `orders.customer_id` → `customers.customer_id`" in md
    assert "customers ||--o{ orders" in md


def test_no_foreign_keys_means_no_diagram():
    schema = parse_schema({"name": "x", "tables": [{"name": "t", "columns": []}]})
    assert render_mermaid_er(schema) == ""
    assert "```mermaid" not in render_schema(schema)
