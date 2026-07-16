"""EXPLAIN QUERY PLAN parsing for SQLite."""

from __future__ import annotations

import re
import sqlite3
from dataclasses import dataclass

from src.queries import QuerySpec


@dataclass(frozen=True)
class QueryPlan:
    raw: list[str]
    summary: str
    uses_scan: bool
    uses_search: bool
    uses_covering_index: bool
    uses_temp_btree: bool
    used_indexes: list[str]


_INDEX_RE = re.compile(r"USING (?:COVERING )?INDEX ([A-Za-z_][A-Za-z0-9_]*)")


def explain_query_plan(
    connection: sqlite3.Connection,
    query: QuerySpec,
    parameters: tuple[object, ...],
) -> QueryPlan:
    rows = connection.execute(f"EXPLAIN QUERY PLAN {query.sql}", parameters).fetchall()
    raw = [str(row[3]) for row in rows]
    upper = " | ".join(raw).upper()
    used_indexes = []
    for line in raw:
        match = _INDEX_RE.search(line)
        if match:
            used_indexes.append(match.group(1))
    uses_search = "SEARCH" in upper
    uses_scan = "SCAN" in upper
    uses_covering_index = "USING COVERING INDEX" in upper
    uses_temp_btree = "USE TEMP B-TREE" in upper
    if uses_search:
        leading = "SEARCH"
    elif uses_scan:
        leading = "SCAN"
    else:
        leading = "OTHER"
    if used_indexes:
        summary = f"{leading} using {', '.join(sorted(set(used_indexes)))}"
    else:
        summary = leading
    if uses_temp_btree:
        summary += " with temp B-tree"
    return QueryPlan(
        raw=raw,
        summary=summary,
        uses_scan=uses_scan,
        uses_search=uses_search,
        uses_covering_index=uses_covering_index,
        uses_temp_btree=uses_temp_btree,
        used_indexes=sorted(set(used_indexes)),
    )
