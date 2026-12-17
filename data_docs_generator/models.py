"""Typed model for a documented schema.

The YAML file a team maintains is parsed into these dataclasses first, so
validation and rendering work on a known shape instead of raw dicts.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Column:
    name: str
    type: str = "TEXT"
    description: str = ""
    nullable: bool = True
    primary_key: bool = False
    unique: bool = False
    example: str = ""
    tags: list[str] = field(default_factory=list)

    @property
    def documented(self) -> bool:
        return bool(self.description.strip())


@dataclass
class ForeignKey:
    column: str
    references_table: str
    references_column: str


@dataclass
class Table:
    name: str
    description: str = ""
    owner: str = ""
    grain: str = ""  # what one row represents, e.g. "one row per order"
    columns: list[Column] = field(default_factory=list)
    foreign_keys: list[ForeignKey] = field(default_factory=list)
    tags: list[str] = field(default_factory=list)

    def column(self, name: str) -> Column | None:
        for col in self.columns:
            if col.name == name:
                return col
        return None

    @property
    def primary_key_columns(self) -> list[str]:
        return [c.name for c in self.columns if c.primary_key]


@dataclass
class Schema:
    name: str
    description: str = ""
    tables: list[Table] = field(default_factory=list)

    def table(self, name: str) -> Table | None:
        for table in self.tables:
            if table.name == name:
                return table
        return None

    @property
    def column_count(self) -> int:
        return sum(len(t.columns) for t in self.tables)

    @property
    def documented_column_count(self) -> int:
        return sum(1 for t in self.tables for c in t.columns if c.documented)

    @property
    def coverage_pct(self) -> float:
        """Share of columns that carry a description, 0-100."""
        if self.column_count == 0:
            return 100.0
        return round(100.0 * self.documented_column_count / self.column_count, 1)
