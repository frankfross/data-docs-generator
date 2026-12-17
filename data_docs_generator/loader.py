"""Load and validate a schema-description YAML file.

Validation is split into errors (the docs would be wrong or misleading:
duplicate names, a foreign key pointing at a table/column that does not
exist, a nullable primary key) and warnings (the docs would be incomplete:
missing descriptions, a table with no declared grain or owner). Errors fail
the CLI; warnings are reported but still generate.
"""

from __future__ import annotations

from pathlib import Path

import yaml

from .models import Column, ForeignKey, Schema, Table


class SchemaError(ValueError):
    """Raised when the YAML is structurally unusable (not just incomplete)."""


def _as_bool(value, field_name: str, where: str) -> bool:
    if isinstance(value, bool):
        return value
    raise SchemaError(f"{where}: '{field_name}' must be true or false, got {value!r}")


def _parse_column(raw, table_name: str) -> Column:
    if not isinstance(raw, dict) or not raw.get("name"):
        raise SchemaError(f"table '{table_name}': every column needs a 'name'")
    where = f"{table_name}.{raw['name']}"
    tags = raw.get("tags") or []
    if not isinstance(tags, list):
        raise SchemaError(f"{where}: 'tags' must be a list")
    primary_key = _as_bool(raw.get("primary_key", False), "primary_key", where)
    return Column(
        name=str(raw["name"]),
        type=str(raw.get("type") or "TEXT"),
        description=str(raw.get("description") or ""),
        # A primary key is implicitly NOT NULL; only an explicit
        # `nullable: true` on a PK is an error (caught in validate()).
        nullable=_as_bool(raw.get("nullable", not primary_key), "nullable", where),
        primary_key=primary_key,
        unique=_as_bool(raw.get("unique", False), "unique", where),
        example=str(raw.get("example") or ""),
        tags=[str(t) for t in tags],
    )


def _parse_foreign_key(raw, table_name: str) -> ForeignKey:
    if not isinstance(raw, dict):
        raise SchemaError(f"table '{table_name}': foreign_keys entries must be mappings")
    try:
        references = str(raw["references"])
        ref_table, ref_column = references.rsplit(".", 1)
    except (KeyError, ValueError):
        raise SchemaError(
            f"table '{table_name}': each foreign key needs 'column' and "
            "'references: other_table.other_column'"
        ) from None
    if not raw.get("column"):
        raise SchemaError(f"table '{table_name}': foreign key is missing 'column'")
    return ForeignKey(
        column=str(raw["column"]),
        references_table=ref_table,
        references_column=ref_column,
    )


def parse_schema(data) -> Schema:
    if not isinstance(data, dict) or not data.get("name"):
        raise SchemaError("schema YAML must be a mapping with a 'name'")
    raw_tables = data.get("tables") or []
    if not isinstance(raw_tables, list):
        raise SchemaError("'tables' must be a list")

    tables = []
    for raw in raw_tables:
        if not isinstance(raw, dict) or not raw.get("name"):
            raise SchemaError("every table needs a 'name'")
        name = str(raw["name"])
        tables.append(
            Table(
                name=name,
                description=str(raw.get("description") or ""),
                owner=str(raw.get("owner") or ""),
                grain=str(raw.get("grain") or ""),
                columns=[_parse_column(c, name) for c in raw.get("columns") or []],
                foreign_keys=[
                    _parse_foreign_key(fk, name) for fk in raw.get("foreign_keys") or []
                ],
                tags=[str(t) for t in raw.get("tags") or []],
            )
        )
    return Schema(
        name=str(data["name"]),
        description=str(data.get("description") or ""),
        tables=tables,
    )


def load_schema(path: str | Path) -> Schema:
    text = Path(path).read_text(encoding="utf-8")
    try:
        data = yaml.safe_load(text)
    except yaml.YAMLError as exc:
        raise SchemaError(f"invalid YAML in {path}: {exc}") from exc
    return parse_schema(data)


def validate(schema: Schema) -> tuple[list[str], list[str]]:
    """Return (errors, warnings) for a parsed schema."""
    errors: list[str] = []
    warnings: list[str] = []

    seen_tables: set[str] = set()
    for table in schema.tables:
        if table.name in seen_tables:
            errors.append(f"duplicate table '{table.name}'")
        seen_tables.add(table.name)

        if not table.description.strip():
            warnings.append(f"table '{table.name}' has no description")
        if not table.grain.strip():
            warnings.append(f"table '{table.name}' does not declare its grain")
        if not table.columns:
            warnings.append(f"table '{table.name}' has no columns")

        seen_columns: set[str] = set()
        for col in table.columns:
            where = f"{table.name}.{col.name}"
            if col.name in seen_columns:
                errors.append(f"duplicate column '{where}'")
            seen_columns.add(col.name)
            if col.primary_key and col.nullable:
                errors.append(f"{where} is a primary key but marked nullable")
            if not col.documented:
                warnings.append(f"column '{where}' has no description")

        for fk in table.foreign_keys:
            where = f"{table.name}.{fk.column}"
            if table.column(fk.column) is None:
                errors.append(f"foreign key column '{where}' is not a column of the table")
            target = schema.table(fk.references_table)
            if target is None:
                errors.append(
                    f"{where} references unknown table '{fk.references_table}'"
                )
            elif target.column(fk.references_column) is None:
                errors.append(
                    f"{where} references unknown column "
                    f"'{fk.references_table}.{fk.references_column}'"
                )

    return errors, warnings
