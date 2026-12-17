"""Render a Schema as Markdown documentation.

Output is deliberately plain Markdown (tables + one Mermaid ER diagram) so it
renders as-is on GitHub and in most internal wikis, and diffs cleanly in a
pull request when the schema YAML changes.
"""

from __future__ import annotations

from .models import Column, Schema, Table


def _escape(text: str) -> str:
    """Keep a value safe inside a Markdown table cell."""
    return text.replace("|", "\\|").replace("\n", " ").strip()


def _column_flags(col: Column) -> str:
    flags = []
    if col.primary_key:
        flags.append("PK")
    if col.unique:
        flags.append("unique")
    if not col.nullable:
        flags.append("not null")
    return ", ".join(flags) or "—"


def render_table(table: Table) -> str:
    lines = [f"## `{table.name}`", ""]
    if table.description:
        lines += [table.description.strip(), ""]
    meta = []
    if table.grain:
        meta.append(f"**Grain:** {table.grain}")
    if table.owner:
        meta.append(f"**Owner:** {table.owner}")
    if table.tags:
        meta.append("**Tags:** " + ", ".join(f"`{t}`" for t in table.tags))
    if meta:
        lines += [" · ".join(meta), ""]

    lines += [
        "| Column | Type | Constraints | Description | Example |",
        "|---|---|---|---|---|",
    ]
    for col in table.columns:
        description = _escape(col.description) or "_undocumented_"
        if col.tags:
            description += " " + " ".join(f"`{t}`" for t in col.tags)
        lines.append(
            f"| `{col.name}` | {col.type} | {_column_flags(col)} "
            f"| {description} | {_escape(col.example) or '—'} |"
        )
    lines.append("")

    if table.foreign_keys:
        lines += ["**Relationships**", ""]
        for fk in table.foreign_keys:
            lines.append(
                f"- `{table.name}.{fk.column}` → "
                f"`{fk.references_table}.{fk.references_column}`"
            )
        lines.append("")

    return "\n".join(lines)


def render_mermaid_er(schema: Schema) -> str:
    """A Mermaid erDiagram block; empty string when there are no FKs."""
    edges = [
        (table.name, fk)
        for table in schema.tables
        for fk in table.foreign_keys
    ]
    if not edges:
        return ""
    lines = ["```mermaid", "erDiagram"]
    for table_name, fk in edges:
        lines.append(
            f'    {fk.references_table} ||--o{{ {table_name} : "{fk.column}"'
        )
    lines.append("```")
    return "\n".join(lines)


def render_schema(schema: Schema) -> str:
    lines = [f"# {schema.name} — data documentation", ""]
    if schema.description:
        lines += [schema.description.strip(), ""]

    lines += [
        f"**{len(schema.tables)} tables · {schema.column_count} columns · "
        f"{schema.coverage_pct}% of columns documented**",
        "",
        "| Table | Grain | Owner | Columns | Documented |",
        "|---|---|---|---|---|",
    ]
    for table in schema.tables:
        documented = sum(1 for c in table.columns if c.documented)
        lines.append(
            f"| [`{table.name}`](#{table.name}) | {_escape(table.grain) or '—'} "
            f"| {_escape(table.owner) or '—'} | {len(table.columns)} "
            f"| {documented}/{len(table.columns)} |"
        )
    lines.append("")

    diagram = render_mermaid_er(schema)
    if diagram:
        lines += ["## Relationships", "", diagram, ""]

    for table in schema.tables:
        lines.append(render_table(table))

    return "\n".join(lines).rstrip() + "\n"
