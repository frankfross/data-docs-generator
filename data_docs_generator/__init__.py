"""Generate Markdown data documentation from a schema-description YAML."""

from .loader import SchemaError, load_schema, parse_schema, validate
from .models import Column, ForeignKey, Schema, Table
from .render import render_schema
from .sqlite_introspect import introspect_sqlite, merge_descriptions, schema_to_yaml

__all__ = [
    "Column",
    "ForeignKey",
    "Schema",
    "SchemaError",
    "Table",
    "introspect_sqlite",
    "load_schema",
    "merge_descriptions",
    "parse_schema",
    "render_schema",
    "schema_to_yaml",
    "validate",
]

__version__ = "0.1.0"
