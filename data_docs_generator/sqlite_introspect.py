"""Scaffold a schema YAML from an existing SQLite database.

This is the bootstrap path: point it at a database, get a YAML skeleton with
every table, column, type, primary key, and foreign key filled in, then add
descriptions by hand. When an existing YAML is supplied, descriptions (and
owner/grain/tags) are carried over by table/column name, so re-scaffolding
after a schema change surfaces new columns without wiping the docs already
written. Columns that disappeared from the database are dropped, which makes
the diff show exactly what changed.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

import yaml

from .models import Column, ForeignKey, Schema, Table


def introspect_sqlite(db_path: str | Path, schema_name: str | None = None) -> Schema:
    conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    try:
        table_names = [
            row[0]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' "
                "AND name NOT LIKE 'sqlite_%' ORDER BY name"
            )
        ]
        tables = []
        for name in table_names:
            columns = []
            for _cid, col_name, col_type, not_null, _default, pk in conn.execute(
                f'PRAGMA table_info("{name}")'
            ):
                columns.append(
                    Column(
                        name=col_name,
                        type=(col_type or "TEXT").upper(),
                        nullable=not bool(not_null) and not bool(pk),
                        primary_key=bool(pk),
                    )
                )
            foreign_keys = []
            for row in conn.execute(f'PRAGMA foreign_key_list("{name}")'):
                # row: id, seq, table, from, to, on_update, on_delete, match
                ref_table, from_col, to_col = row[2], row[3], row[4]
                if to_col is None:  # FK to the target's PK without naming it
                    to_col = _primary_key_of(conn, ref_table)
                if to_col:
                    foreign_keys.append(ForeignKey(from_col, ref_table, to_col))
            tables.append(Table(name=name, columns=columns, foreign_keys=foreign_keys))
    finally:
        conn.close()
    return Schema(name=schema_name or Path(db_path).stem, tables=tables)


def _primary_key_of(conn: sqlite3.Connection, table: str) -> str | None:
    for row in conn.execute(f'PRAGMA table_info("{table}")'):
        if row[5]:  # pk position
            return row[1]
    return None


def merge_descriptions(scaffolded: Schema, existing: Schema) -> Schema:
    """Carry human-written fields from `existing` onto the fresh scaffold."""
    scaffolded.description = existing.description or scaffolded.description
    for table in scaffolded.tables:
        old = existing.table(table.name)
        if old is None:
            continue
        table.description = old.description
        table.owner = old.owner
        table.grain = old.grain
        table.tags = list(old.tags)
        for col in table.columns:
            old_col = old.column(col.name)
            if old_col is not None:
                col.description = old_col.description
                col.example = old_col.example
                col.tags = list(old_col.tags)
                col.unique = old_col.unique
    return scaffolded


def schema_to_yaml(schema: Schema) -> str:
    data: dict = {"name": schema.name}
    if schema.description:
        data["description"] = schema.description
    data["tables"] = []
    for table in schema.tables:
        entry: dict = {"name": table.name}
        if table.description:
            entry["description"] = table.description
        if table.owner:
            entry["owner"] = table.owner
        if table.grain:
            entry["grain"] = table.grain
        if table.tags:
            entry["tags"] = table.tags
        entry["columns"] = []
        for col in table.columns:
            col_entry: dict = {"name": col.name, "type": col.type}
            if col.primary_key:
                col_entry["primary_key"] = True
            if not col.nullable and not col.primary_key:
                col_entry["nullable"] = False
            if col.unique:
                col_entry["unique"] = True
            col_entry["description"] = col.description
            if col.example:
                col_entry["example"] = col.example
            if col.tags:
                col_entry["tags"] = col.tags
            entry["columns"].append(col_entry)
        if table.foreign_keys:
            entry["foreign_keys"] = [
                {
                    "column": fk.column,
                    "references": f"{fk.references_table}.{fk.references_column}",
                }
                for fk in table.foreign_keys
            ]
        data["tables"].append(entry)
    return yaml.safe_dump(data, sort_keys=False, allow_unicode=True)
