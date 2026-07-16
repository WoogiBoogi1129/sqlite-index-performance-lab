"""Allowlisted SQLite index strategies."""

from __future__ import annotations

import re
import sqlite3
import time
from dataclasses import dataclass


@dataclass(frozen=True)
class IndexStrategy:
    name: str
    description: str
    statements: tuple[str, ...]


STRATEGIES: dict[str, IndexStrategy] = {
    "no_index": IndexStrategy(
        name="no_index",
        description="No secondary indexes. The INTEGER PRIMARY KEY rowid remains.",
        statements=(),
    ),
    "single_index": IndexStrategy(
        name="single_index",
        description="Single-column index for high-selectivity author lookups.",
        statements=("CREATE INDEX idx_questions_author ON questions(author_id)",),
    ),
    "composite_index": IndexStrategy(
        name="composite_index",
        description="Composite index for subject filtering plus created_at range/order queries.",
        statements=("CREATE INDEX idx_questions_subject_created ON questions(subject, created_at)",),
    ),
    "over_indexed": IndexStrategy(
        name="over_indexed",
        description=(
            "Comparison group with many indexes; useful for observing lookup, insert, "
            "and storage trade-offs, not a recommended design."
        ),
        statements=(
            "CREATE INDEX idx_questions_author ON questions(author_id)",
            "CREATE INDEX idx_questions_status ON questions(status)",
            "CREATE INDEX idx_questions_category ON questions(category)",
            "CREATE INDEX idx_questions_created ON questions(created_at)",
            "CREATE INDEX idx_questions_subject_created ON questions(subject, created_at)",
        ),
    ),
}

_INDEX_NAME_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def ensure_strategy_name(strategy_name: str) -> IndexStrategy:
    try:
        return STRATEGIES[strategy_name]
    except KeyError as exc:
        raise ValueError(f"Unknown index strategy: {strategy_name}") from exc


def list_indexes(connection: sqlite3.Connection) -> list[str]:
    rows = connection.execute(
        """
        SELECT name
        FROM sqlite_master
        WHERE type = 'index' AND sql IS NOT NULL
        ORDER BY name
        """
    ).fetchall()
    return [str(row[0]) for row in rows]


def drop_user_indexes(connection: sqlite3.Connection) -> None:
    for index_name in list_indexes(connection):
        if not _INDEX_NAME_RE.fullmatch(index_name):
            raise ValueError(f"Unexpected index name: {index_name}")
        connection.execute(f'DROP INDEX IF EXISTS "{index_name}"')
    connection.commit()


def apply_strategy(connection: sqlite3.Connection, strategy_name: str) -> float:
    """Drop prior custom indexes, apply one strategy, run ANALYZE, and return ms."""

    strategy = ensure_strategy_name(strategy_name)
    drop_user_indexes(connection)
    started = time.perf_counter_ns()
    for statement in strategy.statements:
        connection.execute(statement)
    connection.commit()
    elapsed_ms = (time.perf_counter_ns() - started) / 1_000_000
    connection.execute("ANALYZE")
    connection.commit()
    return elapsed_ms
