import pytest

from data_docs_generator import SchemaError, parse_schema, validate

BASE = {
    "name": "shop",
    "tables": [
        {
            "name": "orders",
            "description": "Orders.",
            "grain": "one row per order",
            "columns": [
                {
                    "name": "order_id",
                    "type": "INTEGER",
                    "primary_key": True,
                    "nullable": False,
                    "description": "PK.",
                },
                {"name": "customer_id", "type": "INTEGER", "description": "Buyer."},
            ],
            "foreign_keys": [
                {"column": "customer_id", "references": "customers.customer_id"}
            ],
        },
        {
            "name": "customers",
            "description": "Customers.",
            "grain": "one row per customer",
            "columns": [
                {
                    "name": "customer_id",
                    "type": "INTEGER",
                    "primary_key": True,
                    "nullable": False,
                    "description": "PK.",
                }
            ],
        },
    ],
}


def test_parse_and_validate_clean_schema():
    schema = parse_schema(BASE)
    errors, warnings = validate(schema)
    assert errors == []
    assert warnings == []
    assert schema.coverage_pct == 100.0
    assert schema.table("orders").primary_key_columns == ["order_id"]


def test_missing_name_is_a_schema_error():
    with pytest.raises(SchemaError):
        parse_schema({"tables": []})


def test_column_without_name_is_a_schema_error():
    bad = {"name": "x", "tables": [{"name": "t", "columns": [{"type": "TEXT"}]}]}
    with pytest.raises(SchemaError):
        parse_schema(bad)


def test_non_boolean_flag_is_a_schema_error():
    bad = {
        "name": "x",
        "tables": [
            {"name": "t", "columns": [{"name": "c", "nullable": "sometimes"}]}
        ],
    }
    with pytest.raises(SchemaError):
        parse_schema(bad)


def test_malformed_foreign_key_is_a_schema_error():
    bad = {
        "name": "x",
        "tables": [
            {
                "name": "t",
                "columns": [{"name": "c"}],
                "foreign_keys": [{"column": "c", "references": "no_dot_here"}],
            }
        ],
    }
    with pytest.raises(SchemaError):
        parse_schema(bad)


def test_duplicate_table_and_column_are_errors():
    schema = parse_schema(
        {
            "name": "x",
            "tables": [
                {"name": "t", "columns": [{"name": "c"}, {"name": "c"}]},
                {"name": "t", "columns": []},
            ],
        }
    )
    errors, _ = validate(schema)
    assert any("duplicate table" in e for e in errors)
    assert any("duplicate column" in e for e in errors)


def test_nullable_primary_key_is_an_error():
    schema = parse_schema(
        {
            "name": "x",
            "tables": [
                {
                    "name": "t",
                    "columns": [{"name": "id", "primary_key": True, "nullable": True}],
                }
            ],
        }
    )
    errors, _ = validate(schema)
    assert any("primary key but marked nullable" in e for e in errors)


def test_fk_to_unknown_table_and_column_are_errors():
    schema = parse_schema(
        {
            "name": "x",
            "tables": [
                {
                    "name": "a",
                    "columns": [{"name": "b_id"}, {"name": "c_id"}],
                    "foreign_keys": [
                        {"column": "b_id", "references": "missing.id"},
                        {"column": "c_id", "references": "a.nope"},
                        {"column": "ghost", "references": "a.b_id"},
                    ],
                }
            ],
        }
    )
    errors, _ = validate(schema)
    assert any("unknown table 'missing'" in e for e in errors)
    assert any("unknown column 'a.nope'" in e for e in errors)
    assert any("not a column" in e for e in errors)


def test_missing_descriptions_are_warnings_not_errors():
    schema = parse_schema(
        {"name": "x", "tables": [{"name": "t", "columns": [{"name": "c"}]}]}
    )
    errors, warnings = validate(schema)
    assert errors == []
    assert any("no description" in w for w in warnings)
    assert any("grain" in w for w in warnings)
    assert schema.coverage_pct == 0.0


def test_coverage_percentage_rounds_to_one_decimal():
    schema = parse_schema(
        {
            "name": "x",
            "tables": [
                {
                    "name": "t",
                    "columns": [
                        {"name": "a", "description": "yes"},
                        {"name": "b"},
                        {"name": "c"},
                    ],
                }
            ],
        }
    )
    assert schema.coverage_pct == 33.3
