import sqlite3

import pytest
import yaml

from data_docs_generator import introspect_sqlite, load_schema, merge_descriptions
from data_docs_generator.cli import main

DDL = """
CREATE TABLE authors (
    author_id INTEGER PRIMARY KEY,
    name TEXT NOT NULL
);
CREATE TABLE books (
    book_id INTEGER PRIMARY KEY,
    author_id INTEGER NOT NULL REFERENCES authors,
    title TEXT
);
"""


@pytest.fixture()
def db_path(tmp_path):
    path = tmp_path / "library.db"
    with sqlite3.connect(path) as conn:
        conn.executescript(DDL)
    return path


def test_introspect_tables_columns_and_implicit_fk(db_path):
    schema = introspect_sqlite(db_path)
    assert [t.name for t in schema.tables] == ["authors", "books"]
    books = schema.table("books")
    assert books.primary_key_columns == ["book_id"]
    assert books.column("author_id").nullable is False
    assert books.column("title").nullable is True
    # REFERENCES authors (no column named) resolves to the authors PK.
    fk = books.foreign_keys[0]
    assert (fk.column, fk.references_table, fk.references_column) == (
        "author_id",
        "authors",
        "author_id",
    )


def test_merge_carries_descriptions_and_drops_vanished_columns(db_path):
    existing = load_schema_from_dict()
    merged = merge_descriptions(introspect_sqlite(db_path), existing)
    authors = merged.table("authors")
    assert authors.description == "People who write books."
    assert authors.column("name").description == "Full name."
    # 'pen_name' is in the old YAML but not in the database anymore.
    assert authors.column("pen_name") is None


def load_schema_from_dict():
    from data_docs_generator import parse_schema

    return parse_schema(
        {
            "name": "library",
            "tables": [
                {
                    "name": "authors",
                    "description": "People who write books.",
                    "columns": [
                        {"name": "name", "description": "Full name."},
                        {"name": "pen_name", "description": "Gone column."},
                    ],
                }
            ],
        }
    )


def test_cli_scaffold_then_generate_round_trip(db_path, tmp_path, capsys):
    yaml_path = tmp_path / "schema.yaml"
    assert main(["scaffold", str(db_path), "-o", str(yaml_path)]) == 0

    data = yaml.safe_load(yaml_path.read_text())
    assert data["name"] == "library"
    assert {t["name"] for t in data["tables"]} == {"authors", "books"}

    docs_path = tmp_path / "docs.md"
    assert main(["generate", str(yaml_path), "-o", str(docs_path)]) == 0
    assert "# library — data documentation" in docs_path.read_text()
    assert "0.0% documented" in capsys.readouterr().out


def test_cli_validate_fails_on_errors(tmp_path):
    bad = tmp_path / "bad.yaml"
    bad.write_text(
        "name: x\ntables:\n  - name: t\n    columns:\n"
        "      - name: id\n        primary_key: true\n        nullable: true\n"
    )
    assert main(["validate", str(bad)]) == 1


def test_cli_coverage_gate(tmp_path):
    path = tmp_path / "schema.yaml"
    path.write_text(
        "name: x\ntables:\n  - name: t\n    columns:\n"
        "      - name: a\n        description: documented\n      - name: b\n"
    )
    assert main(["coverage", str(path), "--min", "50"]) == 0
    assert main(["coverage", str(path), "--min", "90"]) == 1


def test_cli_missing_file_returns_2(tmp_path):
    assert main(["generate", str(tmp_path / "nope.yaml")]) == 2
