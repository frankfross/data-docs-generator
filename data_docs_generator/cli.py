"""Command-line interface.

    data-docs generate schema.yaml -o docs.md   # YAML -> Markdown docs
    data-docs validate schema.yaml              # errors fail, warnings report
    data-docs coverage schema.yaml --min 90     # CI gate on documented columns
    data-docs scaffold app.db -o schema.yaml    # SQLite -> YAML skeleton
    data-docs scaffold app.db --merge schema.yaml -o schema.yaml
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .loader import SchemaError, load_schema, validate
from .render import render_schema
from .sqlite_introspect import introspect_sqlite, merge_descriptions, schema_to_yaml


def _load_or_report(path: str):
    try:
        return load_schema(path)
    except (SchemaError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return None


def _report_issues(errors: list[str], warnings: list[str]) -> None:
    for error in errors:
        print(f"error: {error}", file=sys.stderr)
    for warning in warnings:
        print(f"warning: {warning}", file=sys.stderr)


def cmd_generate(args) -> int:
    schema = _load_or_report(args.schema)
    if schema is None:
        return 2
    errors, warnings = validate(schema)
    _report_issues(errors, warnings)
    if errors:
        return 1
    markdown = render_schema(schema)
    if args.output:
        Path(args.output).write_text(markdown, encoding="utf-8")
        print(
            f"wrote {args.output}: {len(schema.tables)} tables, "
            f"{schema.column_count} columns, {schema.coverage_pct}% documented"
        )
    else:
        sys.stdout.write(markdown)
    return 0


def cmd_validate(args) -> int:
    schema = _load_or_report(args.schema)
    if schema is None:
        return 2
    errors, warnings = validate(schema)
    _report_issues(errors, warnings)
    if errors:
        print(f"{len(errors)} error(s), {len(warnings)} warning(s)")
        return 1
    print(
        f"ok: {len(schema.tables)} tables, {schema.column_count} columns, "
        f"{schema.coverage_pct}% documented, {len(warnings)} warning(s)"
    )
    return 0


def cmd_coverage(args) -> int:
    schema = _load_or_report(args.schema)
    if schema is None:
        return 2
    print(
        f"{schema.documented_column_count}/{schema.column_count} columns "
        f"documented ({schema.coverage_pct}%)"
    )
    if schema.coverage_pct < args.min:
        print(f"below the required {args.min}%", file=sys.stderr)
        return 1
    return 0


def cmd_scaffold(args) -> int:
    try:
        schema = introspect_sqlite(args.db, schema_name=args.name)
    except Exception as exc:  # sqlite3.Error and friends
        print(f"error: cannot read {args.db}: {exc}", file=sys.stderr)
        return 2
    if args.merge:
        existing = _load_or_report(args.merge)
        if existing is None:
            return 2
        schema = merge_descriptions(schema, existing)
    text = schema_to_yaml(schema)
    if args.output:
        Path(args.output).write_text(text, encoding="utf-8")
        print(f"wrote {args.output}: {len(schema.tables)} tables scaffolded")
    else:
        sys.stdout.write(text)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="data-docs",
        description="Generate Markdown data documentation from a schema YAML.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("generate", help="render Markdown docs from schema YAML")
    p.add_argument("schema")
    p.add_argument("-o", "--output", help="output file (default: stdout)")
    p.set_defaults(func=cmd_generate)

    p = sub.add_parser("validate", help="check schema YAML for errors/warnings")
    p.add_argument("schema")
    p.set_defaults(func=cmd_validate)

    p = sub.add_parser("coverage", help="report documented-column coverage")
    p.add_argument("schema")
    p.add_argument("--min", type=float, default=0.0, help="fail below this percent")
    p.set_defaults(func=cmd_coverage)

    p = sub.add_parser("scaffold", help="build schema YAML from a SQLite database")
    p.add_argument("db")
    p.add_argument("-o", "--output", help="output file (default: stdout)")
    p.add_argument("--name", help="schema name (default: database file stem)")
    p.add_argument("--merge", help="existing schema YAML to carry descriptions from")
    p.set_defaults(func=cmd_scaffold)

    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
