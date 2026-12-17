# data-docs-generator

Generate Markdown data documentation from a schema-description YAML file —
with validation, a documented-column coverage check you can gate CI on, and a
scaffolder that bootstraps the YAML from an existing SQLite database.

The idea: table/column descriptions live in one YAML file next to the code,
reviewed in pull requests like everything else. The human-readable docs are
generated from it, never edited by hand, so they can't silently drift from
the schema description. This is a local, self-contained demonstration of that
pattern (Python + PyYAML, SQLite for the scaffold path) — not a hosted
catalog product.

## Quickstart

```bash
pip install -r requirements.txt   # PyYAML; pytest for the test suite
pip install -e .                  # provides the `data-docs` command

# Render docs from the bundled example schema
data-docs generate examples/schema.yaml -o examples/docs.md
# wrote examples/docs.md: 3 tables, 13 columns, 100.0% documented

data-docs validate examples/schema.yaml
# ok: 3 tables, 13 columns, 100.0% documented, 0 warning(s)

# Fail a build if documentation coverage drops
data-docs coverage examples/schema.yaml --min 90
# 13/13 columns documented (100.0%)

# Bootstrap a schema YAML from an existing SQLite database
python examples/make_demo_db.py
data-docs scaffold examples/demo.db -o schema.yaml
# ...add descriptions, then later re-scaffold without losing them:
data-docs scaffold examples/demo.db --merge schema.yaml -o schema.yaml
```

Without installing, `python -m data_docs_generator.cli ...` works the same.

## The schema YAML

```yaml
name: retail_warehouse
description: Small retail warehouse.

tables:
  - name: dim_customer
    description: One row per registered customer, current attributes only.
    owner: data-team
    grain: one row per customer        # what one row represents
    tags: [dimension]
    columns:
      - name: customer_id
        type: INTEGER
        primary_key: true              # implicitly NOT NULL
        description: Surrogate key assigned at signup.
        example: "10482"
      - name: email
        type: TEXT
        nullable: false
        unique: true
        description: Login email; also used for order receipts.
        tags: [pii]
  - name: fact_order
    grain: one row per order
    columns:
      - name: customer_id
        type: INTEGER
        nullable: false
        description: Customer who placed the order.
    foreign_keys:
      - column: customer_id
        references: dim_customer.customer_id
```

See [`examples/schema.yaml`](examples/schema.yaml) for the full example and
[`examples/docs.md`](examples/docs.md) for exactly what it generates: an
overview table (grain, owner, per-table documented counts), a Mermaid
`erDiagram` of the foreign keys, and one section per table with a column
table (type, constraints, description, example) and its relationships.

## Design notes

- **Errors vs. warnings.** Validation separates things that would make the
  docs *wrong* — duplicate table/column names, a foreign key pointing at a
  table or column that doesn't exist, a primary key explicitly marked
  nullable — from things that make them *incomplete*: missing descriptions,
  no declared grain. Errors fail `generate`/`validate` (exit 1); warnings are
  printed but docs still generate, and undocumented columns render as
  _undocumented_ so the gap is visible instead of hidden.
- **Coverage as a gate.** `coverage --min N` exits non-zero below N% of
  columns documented, which is the cheap way to stop a new column landing
  with no description. It measures presence of a description, not quality —
  that's what code review is for.
- **Scaffold + merge, not one-shot generation.** Introspecting SQLite
  (`PRAGMA table_info` / `foreign_key_list`, including foreign keys that
  reference a table's primary key without naming the column) produces the
  skeleton; descriptions are written by humans. `--merge` carries existing
  descriptions/owner/grain/tags onto a fresh scaffold by name, so after a
  schema change the diff shows exactly the new columns to document and drops
  columns that no longer exist.
- **Plain Markdown output.** Tables plus one Mermaid block render as-is on
  GitHub and most wikis, and diff cleanly in a PR when the YAML changes.
  Pipe characters in descriptions are escaped so they can't break a table.
- **Typed model in the middle.** YAML is parsed into dataclasses
  (`Schema`/`Table`/`Column`) with structural checks up front (e.g. a
  non-boolean `nullable` is rejected rather than truthiness-coerced), so
  validation and rendering never touch raw dicts.

## Layout

```
data_docs_generator/
  models.py             # Schema / Table / Column dataclasses, coverage math
  loader.py             # YAML parsing + error/warning validation
  render.py             # Markdown + Mermaid ER diagram rendering
  sqlite_introspect.py  # SQLite -> schema scaffold, description merge
  cli.py                # generate / validate / coverage / scaffold
examples/
  schema.yaml           # retail warehouse example (source of truth)
  docs.md               # generated from schema.yaml
  make_demo_db.py       # builds a demo SQLite DB for the scaffold path
tests/                  # 20 pytest tests
```

## Tests

```bash
python -m pytest -q
# 20 passed
```

Coverage includes structural YAML errors, every validation error/warning
class, pipe-escaping and undocumented-column rendering, Mermaid output,
SQLite introspection (including implicit-PK foreign keys), description merge
across a schema change, and the CLI exit codes (0 ok, 1 validation/coverage
failure, 2 unreadable input).
